#!/usr/bin/env python3

import sys
import argparse
from .parser import CrontabParser
from .generator import LaunchdGenerator


def main():
    parser = argparse.ArgumentParser(
        description="Convert crontab entries to launchd plist XML format",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s "0 2 * * * /usr/bin/backup.sh" com.example.backup
  %(prog)s "*/5 * * * * /usr/bin/check.sh" com.example.check
  %(prog)s "@daily /usr/bin/daily.sh" com.example.daily
  %(prog)s -o backup.plist "0 2 * * * /usr/bin/backup.sh" com.example.backup
        """
    )
    
    parser.add_argument(
        "crontab",
        help="Crontab entry to convert (e.g., '0 2 * * * /usr/bin/backup.sh')"
    )
    
    parser.add_argument(
        "label",
        help="Label for the launchd job (e.g., 'com.example.backup')"
    )
    
    parser.add_argument(
        "-o", "--output",
        help="Output file path (default: print to stdout)"
    )
    
    parser.add_argument(
        "-v", "--validate",
        action="store_true",
        help="Validate the crontab entry without generating output"
    )
    
    args = parser.parse_args()
    
    try:
        # Parse the crontab entry
        cron_parser = CrontabParser()
        entry = cron_parser.parse(args.crontab)
        
        if args.validate:
            print(f"✓ Valid crontab entry: {args.crontab}", file=sys.stderr)
            return 0
        
        # Generate launchd XML
        generator = LaunchdGenerator()
        xml_output = generator.generate(entry, args.label)
        
        # Output the result
        if args.output:
            with open(args.output, "w") as f:
                f.write(xml_output)
            print(f"✓ Generated launchd plist: {args.output}", file=sys.stderr)
        else:
            print(xml_output)
        
    except ValueError as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"✗ Unexpected error: {e}", file=sys.stderr)
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())