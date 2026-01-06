import argparse
import json
from pathlib import Path
from typing import Any, Dict

import yaml

from .heatmap import HeatmapBuilder


def load_config(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    text = path.read_text()
    if path.suffix.lower() in {".yaml", ".yml"}:
        return yaml.safe_load(text)
    return json.loads(text)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build weighted heatmaps for prospecting")
    parser.add_argument("config", type=Path, help="Path to YAML/JSON config file describing layers")
    parser.add_argument("--out-png", type=Path, help="Optional PNG output path")
    parser.add_argument("--out-geotiff", type=Path, help="Optional GeoTIFF output path")
    parser.add_argument("--base-dir", type=Path, help="Base directory for relative paths in the config")
    parser.add_argument("--cmap", default="plasma", help="Matplotlib colormap name for PNG output")
    parser.add_argument("--alpha", type=float, default=0.85, help="Alpha for PNG overlay")
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    config = load_config(args.config)
    builder = HeatmapBuilder.from_config(config)
    base_dir = args.base_dir or args.config.parent

    if args.out_png is None and args.out_geotiff is None:
        raise SystemExit("Specify at least one output format via --out-png or --out-geotiff")

    if args.out_png is not None:
        builder.to_png(args.out_png, cmap=args.cmap, alpha=args.alpha, base_dir=base_dir)
        print(f"Wrote PNG heatmap to {args.out_png}")

    if args.out_geotiff is not None:
        builder.to_geotiff(args.out_geotiff, base_dir=base_dir)
        print(f"Wrote GeoTIFF heatmap to {args.out_geotiff}")


if __name__ == "__main__":  # pragma: no cover
    main()
