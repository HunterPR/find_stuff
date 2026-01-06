# find_stuff

Tools for building GIS-informed heatmaps to prioritize prospecting and metal detecting. The toolkit ingests multiple vector datasets (parking lots, campgrounds, hydrology, geology, historic sites, schools, etc.) and combines them into a weighted raster you can export as a PNG or GeoTIFF.

## Quick start

1. Install dependencies into a virtual environment:

   ```bash
   pip install -r requirements.txt
   ```

2. Prepare a YAML (or JSON) config describing your layers. Each layer can point to GeoJSON, Shapefile, or any vector format supported by [GeoPandas](https://geopandas.org). Example:

   ```yaml
   grid_size: [1500, 1500]
   bbox: [-123.5, 44.9, -122.5, 45.7]  # optional if you want to clip to a known box
   layers:
     - name: parking_lots
       path: data/parking.geojson
       weight: 1.25
       influence_meters: 400
     - name: campgrounds
       path: data/campgrounds.geojson
       weight: 1.5
       influence_meters: 600
     - name: historic_sites
       path: data/historic.geojson
       weight: 2.0
       influence_meters: 300
     - name: hydrology
       path: data/waterways.geojson
       weight: 0.75
       influence_meters: 500
   ```

   Use higher weights for features that should exert stronger pull (e.g., historic areas) and tweak `influence_meters` to represent how far that influence should spread.

3. Build a heatmap from the config:

   ```bash
   export PYTHONPATH=src
   python -m find_stuff.cli config/example.yaml --out-png output/heatmap.png --out-geotiff output/heatmap.tif
   ```

   - `--out-png` renders a standalone image (with a colorbar by default).
   - `--out-geotiff` writes a georeferenced raster (EPSG:3857) for GIS tools.
   - `--cmap` and `--alpha` adjust the colormap and transparency for PNG output.

## How it works

- **Layer buffering:** Each dataset is reprojected to Web Mercator (EPSG:3857) and buffered by its `influence_meters` before rasterization. This helps features such as trailheads, schools, or creeks radiate influence beyond their exact footprint.
- **Weighted combination:** Layers are rasterized into a shared grid and summed using the provided weights, producing a composite score surface.
- **Exports:** Save the composite grid as a PNG for quick sharing or as a GeoTIFF when you want to overlay in GIS software or on web maps.

## Data ideas

Feed the builder with any vectors that correlate with promising ground:

- Parking lots, trailheads, and campgrounds to find accessible spots.
- Historic parcels, archaeological inventories, or old map features.
- Schools, churches, fairgrounds, and other high-traffic community sites.
- Geology layers (placer deposits, contacts, faults) and hydrology (streams, terraces) for prospecting.
- Travel pullouts, boat ramps, and park amenities.

Balance the weights to emphasize what matters most for your search style.
