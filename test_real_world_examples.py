#!/usr/bin/env python3
"""
Test real-world crontab examples and validate them with plutil.
This script validates common crontab patterns that users actually use.
"""

import sys
import subprocess
import tempfile
import os
from pathlib import Path

# Add the project to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from crontab_to_launchd.parser import CrontabParser
from crontab_to_launchd.generator import LaunchdGenerator


def validate_with_plutil(xml_content):
    """Validate XML content using plutil."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.plist', delete=False) as f:
        f.write(xml_content)
        temp_path = f.name
    
    try:
        result = subprocess.run(['plutil', '-lint', temp_path], capture_output=True, text=True)
        return result.returncode == 0, result.stdout + result.stderr
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def test_real_world_examples():
    """Test real-world crontab examples."""
    parser = CrontabParser()
    generator = LaunchdGenerator()
    
    # Real-world examples from various sources
    examples = [
        # System maintenance
        ("0 2 * * * /usr/bin/updatedb", "com.example.updatedb", "Update locate database daily"),
        ("0 3 * * 0 /usr/bin/weekly_backup.sh", "com.example.weekly_backup", "Weekly system backup"),
        ("0 0 1 * * /usr/bin/monthly_cleanup.sh", "com.example.monthly_cleanup", "Monthly cleanup"),
        
        # Log rotation and cleanup
        ("0 0 * * * /usr/sbin/logrotate /etc/logrotate.conf", "com.example.logrotate", "Daily log rotation"),
        ("30 23 * * * find /tmp -type f -atime +7 -delete", "com.example.tmp_cleanup", "Clean old temp files"),
        
        # Web server maintenance
        ("0 4 * * * /usr/bin/certbot renew --quiet", "com.example.certbot", "SSL certificate renewal"),
        ("*/15 * * * * /usr/bin/check_website.sh", "com.example.website_check", "Website monitoring"),
        ("0 2 * * 1 /usr/bin/analyze_logs.py", "com.example.log_analysis", "Weekly log analysis"),
        
        # Database maintenance
        ("0 1 * * * pg_dump mydb > /backups/mydb_$(date +%Y%m%d).sql", "com.example.db_backup", "Daily database backup"),
        ("0 3 * * 0 /usr/bin/vacuum_db.sh", "com.example.db_vacuum", "Weekly database maintenance"),
        
        # Development and CI
        ("*/10 * * * * /usr/bin/git_sync.sh", "com.example.git_sync", "Git repository sync"),
        ("0 */4 * * * /usr/bin/run_tests.py", "com.example.tests", "Run automated tests"),
        ("0 6 * * 1-5 /usr/bin/build_project.sh", "com.example.build", "Weekday builds"),
        
        # System monitoring
        ("*/5 * * * * /usr/bin/check_disk_space.sh", "com.example.disk_check", "Monitor disk space"),
        ("0 */1 * * * /usr/bin/check_services.py", "com.example.service_check", "Check system services"),
        ("*/30 * * * * /usr/bin/temperature_monitor.sh", "com.example.temp_monitor", "Temperature monitoring"),
        
        # Personal automation
        ("0 9 * * 1 /usr/bin/weekly_report.py", "com.example.weekly_report", "Weekly report generation"),
        ("30 17 * * 1-5 /usr/bin/end_of_day.sh", "com.example.end_of_day", "End of workday routine"),
        ("0 0 * * * /usr/bin/backup_photos.sh", "com.example.photo_backup", "Daily photo backup"),
        
        # Special patterns
        ("@reboot /usr/bin/startup_services.sh", "com.example.startup", "Run services at boot"),
        ("@daily /usr/bin/daily_maintenance.sh", "com.example.daily", "Daily maintenance tasks"),
        ("@weekly /usr/bin/weekly_report.py", "com.example.weekly", "Weekly report"),
        
        # Complex business logic
        ("0 9,12,15 * * 1-5 /usr/bin/business_check.sh", "com.example.business", "Business hours checks"),
        ("*/20 8-18 * * 1-5 /usr/bin/office_monitor.py", "com.example.office", "Office hours monitoring"),
        ("0 0 1,15 * * /usr/bin/bimonthly_task.sh", "com.example.bimonthly", "Bi-monthly tasks"),
        
        # Edge cases
        ("59 23 31 12 * /usr/bin/year_end.sh", "com.example.year_end", "Year-end processing"),
        ("0 0 29 2 * /usr/bin/leap_year.sh", "com.example.leap_year", "Leap year task"),
        ("*/5 0-6,18-23 * * * /usr/bin/off_hours.sh", "com.example.off_hours", "Off-hours monitoring"),
    ]
    
    print(f"Testing {len(examples)} real-world crontab examples...")
    print("=" * 70)
    
    passed = 0
    failed = 0
    
    for i, (crontab_expr, label, description) in enumerate(examples, 1):
        try:
            # Parse and generate XML
            entry = parser.parse(crontab_expr)
            xml_output = generator.generate(entry, label)
            
            # Validate with plutil
            is_valid, message = validate_with_plutil(xml_output)
            
            if is_valid:
                print(f"✓ {i:2d}. {description}")
                passed += 1
            else:
                print(f"✗ {i:2d}. {description}")
                print(f"    Expression: {crontab_expr}")
                print(f"    Error: {message}")
                failed += 1
                
        except Exception as e:
            print(f"✗ {i:2d}. {description}")
            print(f"    Expression: {crontab_expr}")
            print(f"    Exception: {e}")
            failed += 1
    
    print("=" * 70)
    print(f"Results: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All real-world examples validate successfully!")
        return 0
    else:
        print("❌ Some examples failed validation")
        return 1


def test_edge_cases():
    """Test edge cases that might cause issues."""
    parser = CrontabParser()
    generator = LaunchdGenerator()
    
    edge_cases = [
        # Commands with special characters
        ("0 0 * * * /bin/echo 'Hello World!'", "com.test.echo"),
        ("0 0 * * * /bin/sh -c 'ls | wc -l'", "com.test.pipe"),
        ("0 0 * * * FOO=\"bar baz\" /usr/bin/env", "com.test.env"),
        
        # Very long commands
        ("0 0 * * * /very/long/path/to/some/deep/directory/script.sh --arg1 value1 --arg2 'value with spaces' --arg3", "com.test.long"),
        
        # Unicode in paths (if supported)
        ("0 0 * * * /usr/bin/test", "com.test.unicode"),
        
        # Large interval patterns
        ("* * * * * /usr/bin/every_minute.sh", "com.test.every_minute"),
        
        # Complex combinations
        ("0,5,10,15,20,25,30,35,40,45,50,55 * * * * /usr/bin/frequent.sh", "com.test.frequent"),
    ]
    
    print(f"Testing {len(edge_cases)} edge cases...")
    print("=" * 50)
    
    passed = 0
    failed = 0
    
    for i, (crontab_expr, label) in enumerate(edge_cases, 1):
        try:
            entry = parser.parse(crontab_expr)
            xml_output = generator.generate(entry, label)
            is_valid, message = validate_with_plutil(xml_output)
            
            if is_valid:
                print(f"✓ {i}. {crontab_expr[:50]}{'...' if len(crontab_expr) > 50 else ''}")
                passed += 1
            else:
                print(f"✗ {i}. {crontab_expr}")
                print(f"   Error: {message}")
                failed += 1
                
        except Exception as e:
            print(f"✗ {i}. {crontab_expr}")
            print(f"   Exception: {e}")
            failed += 1
    
    print("=" * 50)
    print(f"Edge cases: {passed} passed, {failed} failed")
    return failed


if __name__ == "__main__":
    print("Real-World Crontab to Launchd Validation Test")
    print("=" * 70)
    
    # Check if plutil is available
    try:
        result = subprocess.run(['plutil', '-help'], capture_output=True)
        if result.returncode != 0:
            print("❌ plutil not available - this test requires macOS")
            sys.exit(1)
    except FileNotFoundError:
        print("❌ plutil not found - this test requires macOS")
        sys.exit(1)
    
    print("✓ plutil is available")
    print()
    
    # Run tests
    exit_code = test_real_world_examples()
    
    print()
    edge_failures = test_edge_cases()
    
    if exit_code == 0 and edge_failures == 0:
        print("\n🎉 All tests passed! Generated plists are valid for macOS launchd.")
        sys.exit(0)
    else:
        print("\n❌ Some tests failed.")
        sys.exit(1)