#!/usr/bin/env python3
"""
Optimize GeoJSON files to MBTiles format using Tippecanoe

This script converts GeoJSON files to vector tiles (MBTiles) for optimized
map rendering. It uses tippecanoe to create multi-zoom level tiles with
automatic simplification for dense areas.

Usage:
    python optimize_geojson.py <input.geojson> <output.mbtiles>
    python optimize_geojson.py --input data/facilities.geojson --output tiles/facilities.mbtiles
    python optimize_geojson.py --all  # Process all GeoJSON files in data/

Requirements:
    - Install via pip: pip install tippecanoe
    - Alternative system installation:
        - macOS: brew install tippecanoe
        - Ubuntu: sudo apt-get install tippecanoe
        - Build from source: https://github.com/felt/tippecanoe
"""

import subprocess
import sys
import json
from pathlib import Path
from typing import Optional
import argparse

# Try to import tippecanoe Python package
try:
    import tippecanoe
    HAS_TIPPECANOE_PIP = True
except ImportError:
    HAS_TIPPECANOE_PIP = False


class GeoJSONOptimizer:
    """Optimize GeoJSON files to MBTiles using Tippecanoe"""
    
    def __init__(
        self,
        min_zoom: int = 0,
        max_zoom: int = 12,
        force: bool = True,
        drop_densest: bool = True,
        extend_zooms: bool = True,
        no_tile_compression: bool = True,
        layer_name: Optional[str] = None,
        simplification: Optional[int] = None,
        buffer: Optional[int] = None
    ):
        """
        Initialize optimizer with tippecanoe settings
        
        Args:
            min_zoom: Minimum zoom level (0 = whole world)
            max_zoom: Maximum zoom level (higher = more detail)
            force: Overwrite existing output file
            drop_densest: Automatically simplify dense areas
            extend_zooms: Add zoom levels if still dropping features
            no_tile_compression: Disable tile compression for faster processing
            layer_name: Custom layer name in the MBTiles
            simplification: Simplification level (higher = more simplified)
            buffer: Buffer size in pixels
        """
        self.min_zoom = min_zoom
        self.max_zoom = max_zoom
        self.force = force
        self.drop_densest = drop_densest
        self.extend_zooms = extend_zooms
        self.no_tile_compression = no_tile_compression
        self.layer_name = layer_name
        self.simplification = simplification
        self.buffer = buffer
        
    def check_tippecanoe_installed(self) -> tuple[bool, str]:
        """
        Check if tippecanoe is installed
        
        Returns:
            Tuple of (is_installed, method) where method is 'pip' or 'binary'
        """
        # First check if pip package is available
        if HAS_TIPPECANOE_PIP:
            return (True, 'pip')
        
        # Fall back to checking for binary
        try:
            result = subprocess.run(
                ['tippecanoe', '--version'],
                capture_output=True,
                text=True,
                check=False
            )
            if result.returncode == 0:
                return (True, 'binary')
        except FileNotFoundError:
            pass
        
        return (False, None)
    
    def validate_geojson(self, geojson_path: Path) -> bool:
        """Validate that the input is a valid GeoJSON file"""
        try:
            with open(geojson_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            if data.get('type') not in ['FeatureCollection', 'Feature']:
                print(f"❌ Invalid GeoJSON: type must be FeatureCollection or Feature")
                return False
                
            if data.get('type') == 'FeatureCollection' and 'features' not in data:
                print(f"❌ Invalid GeoJSON: FeatureCollection missing 'features' array")
                return False
                
            return True
        except json.JSONDecodeError as e:
            print(f"❌ Invalid JSON: {e}")
            return False
        except Exception as e:
            print(f"❌ Error reading file: {e}")
            return False
    
    def optimize(self, input_path: str, output_path: str) -> bool:
        """
        Optimize GeoJSON to MBTiles using Tippecanoe
        
        Args:
            input_path: Path to input GeoJSON file
            output_path: Path to output MBTiles file
            
        Returns:
            True if successful, False otherwise
        """
        input_file = Path(input_path)
        output_file = Path(output_path)
        
        # Validation
        if not input_file.exists():
            print(f"❌ Input file not found: {input_path}")
            return False
            
        if not input_file.suffix.lower() in ['.geojson', '.json']:
            print(f"❌ Input must be a GeoJSON file (.geojson or .json)")
            return False
        
        if not self.validate_geojson(input_file):
            return False
        
        is_installed, method = self.check_tippecanoe_installed()
        if not is_installed:
            print(f"❌ Tippecanoe is not installed!")
            print(f"   Install with pip (recommended):")
            print(f"   pip install tippecanoe")
            print(f"")
            print(f"   Alternative system installation:")
            print(f"   - macOS: brew install tippecanoe")
            print(f"   - Ubuntu: sudo apt-get install tippecanoe")
            print(f"   - Build from source: https://github.com/felt/tippecanoe")
            return False
        
        # Create output directory if it doesn't exist
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Build tippecanoe command
        cmd = [
            'tippecanoe',
            '-o', str(output_file),
            '-Z', str(self.min_zoom),
            '-z', str(self.max_zoom),
        ]
        
        if self.drop_densest:
            cmd.append('--drop-densest-as-needed')
            
        if self.extend_zooms:
            cmd.append('--extend-zooms-if-still-dropping')
            
        if self.force:
            cmd.append('--force')
            
        if self.no_tile_compression:
            cmd.append('--no-tile-compression')
            
        if self.layer_name:
            cmd.extend(['-l', self.layer_name])
            
        if self.simplification is not None:
            cmd.extend(['-S', str(self.simplification)])
            
        if self.buffer is not None:
            cmd.extend(['-b', str(self.buffer)])
        
        # Add input file
        cmd.append(str(input_file))
        
        # Print command info
        print(f"🚀 Optimizing GeoJSON to MBTiles...")
        print(f"   Input:  {input_path}")
        print(f"   Output: {output_path}")
        print(f"   Zoom:   {self.min_zoom} → {self.max_zoom}")
        print(f"   Method: {method}")
        print(f"   Command: {' '.join(cmd)}")
        print()
        
        try:
            # Use Python package if available, otherwise use binary
            if method == 'pip' and HAS_TIPPECANOE_PIP:
                # Build options dict for Python API
                options = {
                    'output': str(output_file),
                    'minimum_zoom': self.min_zoom,
                    'maximum_zoom': self.max_zoom,
                }
                
                if self.drop_densest:
                    options['drop_densest_as_needed'] = True
                if self.extend_zooms:
                    options['extend_zooms_if_still_dropping'] = True
                if self.force:
                    options['force'] = True
                if self.no_tile_compression:
                    options['no_tile_compression'] = True
                if self.layer_name:
                    options['layer'] = self.layer_name
                if self.simplification is not None:
                    options['simplification'] = self.simplification
                if self.buffer is not None:
                    options['buffer'] = self.buffer
                
                # Call tippecanoe Python API
                try:
                    tippecanoe.run(str(input_file), **options)
                    success = True
                except Exception as e:
                    print(f"❌ Tippecanoe Python API failed: {e}")
                    success = False
            else:
                # Use binary via subprocess
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    check=False
                )
                success = result.returncode == 0
            
            if success:
                # Get file size
                size_mb = output_file.stat().st_size / (1024 * 1024)
                print(f"✅ Success! Created {output_path} ({size_mb:.2f} MB)")
                
                # Show any warnings/info from tippecanoe (only for binary method)
                if method == 'binary' and 'result' in locals() and result.stderr:
                    print("\nTippecanoe output:")
                    print(result.stderr)
                    
                return True
            else:
                if method == 'binary':
                    print(f"❌ Tippecanoe failed with exit code {result.returncode}")
                    if result.stderr:
                        print(f"\nError output:")
                        print(result.stderr)
                return False
                
        except Exception as e:
            print(f"❌ Error running tippecanoe: {e}")
            return False
    
    def optimize_batch(self, input_dir: str, output_dir: str, pattern: str = "*.geojson") -> dict:
        """
        Optimize all GeoJSON files in a directory
        
        Args:
            input_dir: Directory containing GeoJSON files
            output_dir: Directory for MBTiles output
            pattern: File pattern to match (default: *.geojson)
            
        Returns:
            Dictionary with success/failure counts and file lists
        """
        input_path = Path(input_dir)
        output_path = Path(output_dir)
        
        if not input_path.exists():
            print(f"❌ Input directory not found: {input_dir}")
            return {'success': 0, 'failed': 0, 'files': []}
        
        # Find all matching files
        geojson_files = list(input_path.glob(pattern))
        
        if not geojson_files:
            print(f"❌ No files matching '{pattern}' found in {input_dir}")
            return {'success': 0, 'failed': 0, 'files': []}
        
        print(f"📁 Found {len(geojson_files)} GeoJSON file(s)")
        print()
        
        results = {
            'success': 0,
            'failed': 0,
            'files': []
        }
        
        for geojson_file in geojson_files:
            # Generate output filename
            output_file = output_path / f"{geojson_file.stem}.mbtiles"
            
            success = self.optimize(str(geojson_file), str(output_file))
            
            if success:
                results['success'] += 1
                results['files'].append({
                    'input': str(geojson_file),
                    'output': str(output_file),
                    'status': 'success'
                })
            else:
                results['failed'] += 1
                results['files'].append({
                    'input': str(geojson_file),
                    'output': str(output_file),
                    'status': 'failed'
                })
            
            print()  # Blank line between files
        
        # Print summary
        print("=" * 60)
        print(f"📊 Summary:")
        print(f"   ✅ Success: {results['success']}")
        print(f"   ❌ Failed:  {results['failed']}")
        print(f"   📝 Total:   {len(geojson_files)}")
        
        return results


def main():
    """Main entry point for CLI"""
    parser = argparse.ArgumentParser(
        description='Optimize GeoJSON files to MBTiles using Tippecanoe',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage
  python optimize_geojson.py input.geojson output.mbtiles
  
  # With custom zoom levels
  python optimize_geojson.py --min-zoom 2 --max-zoom 14 input.geojson output.mbtiles
  
  # Custom layer name
  python optimize_geojson.py --layer facilities input.geojson output.mbtiles
  
  # Batch process all GeoJSON in a directory
  python optimize_geojson.py --batch --input-dir data/ --output-dir tiles/
        """
    )
    
    # Input/Output
    parser.add_argument('input', nargs='?', help='Input GeoJSON file')
    parser.add_argument('output', nargs='?', help='Output MBTiles file')
    
    # Batch mode
    parser.add_argument('--batch', action='store_true', help='Process all GeoJSON files in a directory')
    parser.add_argument('--input-dir', default='data/', help='Input directory for batch mode (default: data/)')
    parser.add_argument('--output-dir', default='tiles/', help='Output directory for batch mode (default: tiles/)')
    parser.add_argument('--pattern', default='*.geojson', help='File pattern for batch mode (default: *.geojson)')
    
    # Tippecanoe options
    parser.add_argument('-Z', '--min-zoom', type=int, default=0, help='Minimum zoom level (default: 0)')
    parser.add_argument('-z', '--max-zoom', type=int, default=12, help='Maximum zoom level (default: 12)')
    parser.add_argument('-l', '--layer', help='Layer name in MBTiles')
    parser.add_argument('-S', '--simplification', type=int, help='Simplification level')
    parser.add_argument('-b', '--buffer', type=int, help='Buffer size in pixels')
    parser.add_argument('--no-drop-densest', action='store_true', help='Disable automatic simplification')
    parser.add_argument('--no-extend-zooms', action='store_true', help='Disable automatic zoom extension')
    parser.add_argument('--no-force', action='store_true', help='Do not overwrite existing files')
    parser.add_argument('--tile-compression', action='store_true', help='Enable tile compression (slower)')
    
    args = parser.parse_args()
    
    # Create optimizer
    optimizer = GeoJSONOptimizer(
        min_zoom=args.min_zoom,
        max_zoom=args.max_zoom,
        force=not args.no_force,
        drop_densest=not args.no_drop_densest,
        extend_zooms=not args.no_extend_zooms,
        no_tile_compression=not args.tile_compression,
        layer_name=args.layer,
        simplification=args.simplification,
        buffer=args.buffer
    )
    
    # Batch mode or single file mode
    if args.batch:
        results = optimizer.optimize_batch(
            args.input_dir,
            args.output_dir,
            args.pattern
        )
        sys.exit(0 if results['failed'] == 0 else 1)
    else:
        # Single file mode - require input and output
        if not args.input or not args.output:
            parser.error('input and output are required for single file mode (or use --batch)')
        
        success = optimizer.optimize(args.input, args.output)
        sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()

