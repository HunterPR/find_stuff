from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio import features
from rasterio.transform import from_bounds

from .layers import DataLayer


@dataclass
class HeatmapBuilder:
    """
    Combine multiple vector layers into a weighted raster heatmap.

    The builder rasterizes each vector layer into a shared grid using the
    provided bounding box and resolution. Each layer is buffered by its
    ``influence_meters`` value before rasterization to more realistically
    spread influence around points of interest such as trailheads or parking
    lots.
    """

    layers: List[DataLayer] = field(default_factory=list)
    grid_size: Tuple[int, int] = (1024, 1024)
    bbox: Optional[Tuple[float, float, float, float]] = None  # (min_lon, min_lat, max_lon, max_lat)

    def _read_layer(self, layer: DataLayer, base_dir: Optional[Path] = None) -> gpd.GeoDataFrame:
        """Load a vector layer and reproject to Web Mercator for uniform distances."""
        resolved = layer.resolve(base_dir)
        gdf = gpd.read_file(resolved)
        if gdf.crs is None:
            raise ValueError(f"Layer {resolved} is missing CRS information")
        gdf = gdf.to_crs(epsg=3857)
        if gdf.empty:
            raise ValueError(f"Layer {resolved} contains no geometries")
        buffered = gdf.copy()
        buffered["geometry"] = gdf.geometry.buffer(layer.influence_meters)
        return buffered

    def _determine_bounds(self, projected_layers: Sequence[gpd.GeoDataFrame]) -> Tuple[float, float, float, float]:
        if self.bbox is not None:
            bbox_series = gpd.GeoSeries.from_bounds(*self.bbox, crs="EPSG:4326").to_crs(epsg=3857)
            return tuple(bbox_series.total_bounds)  # type: ignore[return-value]

        minx, miny, maxx, maxy = None, None, None, None
        for gdf in projected_layers:
            gxmin, gymin, gxmax, gymax = gdf.total_bounds
            minx = gxmin if minx is None else min(minx, gxmin)
            miny = gymin if miny is None else min(miny, gymin)
            maxx = gxmax if maxx is None else max(maxx, gxmax)
            maxy = gymax if maxy is None else max(maxy, gymax)
        if None in (minx, miny, maxx, maxy):
            raise ValueError("Unable to compute bounds from provided layers")
        return float(minx), float(miny), float(maxx), float(maxy)

    def rasterize(self, base_dir: Optional[Path] = None) -> Tuple[np.ndarray, Tuple[float, float, float, float]]:
        """
        Rasterize all configured layers into a combined score grid.

        Returns a tuple of the 2D numpy array and the bounds used to build it.
        """

        if not self.layers:
            raise ValueError("No layers supplied to HeatmapBuilder")

        projected_layers = [self._read_layer(layer, base_dir) for layer in self.layers]
        bounds = self._determine_bounds(projected_layers)
        width, height = self.grid_size
        transform = from_bounds(*bounds, width=width, height=height)

        accumulator = np.zeros((height, width), dtype=float)
        for layer, gdf in zip(self.layers, projected_layers):
            shapes = ((geom, layer.weight) for geom in gdf.geometry)
            layer_raster = features.rasterize(
                shapes=shapes,
                out_shape=(height, width),
                transform=transform,
                fill=0.0,
                all_touched=True,
                dtype=float,
            )
            accumulator += layer_raster
        return accumulator, bounds

    def to_png(
        self,
        output_path: Path,
        cmap: str = "plasma",
        base_dir: Optional[Path] = None,
        alpha: float = 0.85,
        add_colorbar: bool = True,
    ) -> None:
        """Render the combined heatmap to a PNG image."""

        grid, _ = self.rasterize(base_dir=base_dir)
        fig, ax = plt.subplots(figsize=(12, 10))
        handle = ax.imshow(grid, cmap=cmap, alpha=alpha)
        ax.set_axis_off()
        if add_colorbar:
            fig.colorbar(handle, ax=ax, fraction=0.025, pad=0.02, label="Composite weight")
        plt.tight_layout()
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=200)
        plt.close(fig)

    def to_geotiff(self, output_path: Path, base_dir: Optional[Path] = None) -> None:
        """Export the combined heatmap as a georeferenced GeoTIFF."""

        grid, bounds = self.rasterize(base_dir=base_dir)
        width, height = self.grid_size
        transform = from_bounds(*bounds, width=width, height=height)
        meta = {
            "driver": "GTiff",
            "height": height,
            "width": width,
            "count": 1,
            "dtype": "float32",
            "crs": "EPSG:3857",
            "transform": transform,
        }
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with rasterio.open(output_path, "w", **meta) as dst:
            dst.write(grid.astype("float32"), 1)

    @classmethod
    def from_config(cls, config: dict, base_dir: Optional[Path] = None) -> "HeatmapBuilder":
        """
        Create a builder from a dict-based configuration.

        The config format:
        {
            "grid_size": [1024, 1024],
            "bbox": [min_lon, min_lat, max_lon, max_lat],  # optional
            "layers": [
                {"path": "data/parking.geojson", "weight": 1.5, "influence_meters": 400, "name": "Parking"}
            ]
        }
        """

        layers_config: Iterable[dict] = config.get("layers", [])
        layers = [
            DataLayer(
                path=Path(entry["path"]),
                weight=float(entry.get("weight", 1.0)),
                influence_meters=float(entry.get("influence_meters", 250.0)),
                name=entry.get("name"),
            )
            for entry in layers_config
        ]
        grid_size = tuple(config.get("grid_size", (1024, 1024)))  # type: ignore[assignment]
        bbox = config.get("bbox")
        return cls(layers=layers, grid_size=grid_size, bbox=bbox)
