from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class DataLayer:
    """
    Description of a vector layer that will contribute to the heatmap.

    Attributes:
        path: Path to a supported GIS vector file (e.g., GeoJSON, Shapefile).
        weight: Multiplier applied to this layer when combining with others.
        influence_meters: Distance in meters to buffer each geometry to
            represent its influence in the rasterized heatmap.
        name: Optional human-friendly identifier used in logs and metadata.
    """

    path: Path
    weight: float
    influence_meters: float = 250.0
    name: Optional[str] = None

    def resolve(self, base_dir: Optional[Path] = None) -> Path:
        """Return an absolute path, optionally resolved relative to base_dir."""
        if base_dir is None:
            return Path(self.path).expanduser().resolve()
        return (base_dir / self.path).expanduser().resolve()
