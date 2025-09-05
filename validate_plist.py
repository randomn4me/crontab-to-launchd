#!/usr/bin/env python3
"""
Helper script to validate generated plist files using plutil.
Can be used independently to check any crontab conversion.
"""

import sys
import argparse
import subprocess
import tempfile
import os
from pathlib import Path

# Add the project to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from crontab_to_launchd.parser import CrontabParser
from crontab_to_launchd.generator import LaunchdGenerator


def validate_plist_with_plutil(plist_content):
    """Validate plist content using macOS plutil command."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.plist', delete=False) as f:
        f.write(plist_content)
        temp_path = f.name
    
    try:
        # Run plutil -lint
        result = subprocess.run(
            ['plutil', '-lint', temp_path],
            capture_output=True,
            text=True
        )
        
        return result.returncode == 0, result.stdout + result.stderr
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def validate_plist_file(file_path):
    """Validate an existing plist file."""
    result = subprocess.run(
        ['plutil', '-lint', file_path],
        capture_output=True,
        text=True
    )
    
    return result.returncode == 0, result.stdout + result.stderr


def main():
    parser = argparse.ArgumentParser(
        description="Validate crontab conversions using plutil",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s -c "0 2 * * * /usr/bin/backup.sh" -l com.example.backup
  %(prog)s -f existing.plist
  %(prog)s -c "@daily /usr/bin/cleanup.sh" -l com.example.cleanup -o validated.plist
        """
    )
    
    parser.add_argument(
        "-c", "--crontab",
        help="Crontab expression to convert and validate"
    )
    
    parser.add_argument(
        "-l", "--label",
        help="Label for the launchd job (required with -c)"
    )
    
    parser.add_argument(
        "-f", "--file",
        help="Existing plist file to validate"
    )
    
    parser.add_argument(
        "-o", "--output",
        help="Output file for generated plist (optional)"
    )
    
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Verbose output"
    )
    
    args = parser.parse_args()
    
    if not args.crontab and not args.file:
        parser.error("Either --crontab or --file must be specified")
    
    if args.crontab and not args.label:
        parser.error("--label is required when using --crontab")
    
    try:
        if args.file:
            # Validate existing file
            print(f"Validating existing plist: {args.file}")
            is_valid, message = validate_plist_file(args.file)
            
            if is_valid:
                print("✓ Valid plist file")
                return 0
            else:
                print(f"✗ Invalid plist file: {message}")
                return 1
        
        else:
            # Convert crontab and validate
            print(f"Converting crontab: {args.crontab}")
            print(f"Label: {args.label}")
            
            # Parse and generate
            cron_parser = CrontabParser()
            generator = LaunchdGenerator()
            
            entry = cron_parser.parse(args.crontab)
            plist_content = generator.generate(entry, args.label)
            
            if args.verbose:
                print("\nGenerated plist content:")
                print("-" * 50)
                print(plist_content)
                print("-" * 50)
            
            # Validate with plutil
            is_valid, message = validate_plist_with_plutil(plist_content)
            
            if is_valid:
                print("✓ Generated plist is valid")
                
                # Save to file if requested
                if args.output:
                    with open(args.output, 'w') as f:
                        f.write(plist_content)
                    print(f"✓ Saved to {args.output}")
                
                return 0
            else:
                print(f"✗ Generated plist is invalid: {message}")
                return 1
    
    except subprocess.CalledProcessError as e:
        print(f"✗ Error running plutil: {e}")
        return 1
    except Exception as e:
        print(f"✗ Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())