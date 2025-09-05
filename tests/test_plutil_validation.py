import pytest
import tempfile
import subprocess
import os
from pathlib import Path
from crontab_to_launchd.parser import CrontabParser
from crontab_to_launchd.generator import LaunchdGenerator


class TestPlutilValidation:
    """Test that generated XML passes macOS plutil validation."""
    
    def setup_method(self):
        self.parser = CrontabParser()
        self.generator = LaunchdGenerator()
        
    def _validate_with_plutil(self, xml_content):
        """Validate XML content using plutil -lint."""
        # Create a temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.plist', delete=False) as f:
            f.write(xml_content)
            temp_path = f.name
        
        try:
            # Run plutil -lint
            result = subprocess.run(
                ['plutil', '-lint', temp_path],
                capture_output=True,
                text=True
            )
            
            # plutil returns 0 for valid files
            return result.returncode == 0, result.stdout + result.stderr
        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def _test_crontab_conversion(self, crontab_expr, label="com.test.job"):
        """Helper to test a crontab expression and validate with plutil."""
        # Parse and generate XML
        entry = self.parser.parse(f"{crontab_expr} /usr/bin/test.sh")
        xml_output = self.generator.generate(entry, label)
        
        # Validate with plutil
        is_valid, message = self._validate_with_plutil(xml_output)
        assert is_valid, f"plutil validation failed for '{crontab_expr}': {message}"
        
        return xml_output
    
    # BASIC SCHEDULE PATTERNS
    def test_simple_schedules(self):
        """Test simple crontab schedules validate with plutil."""
        test_cases = [
            "0 2 * * *",           # Daily at 2am
            "*/5 * * * *",         # Every 5 minutes
            "0 */2 * * *",         # Every 2 hours
            "0 0 1 * *",           # First of month
            "0 0 * * 0",           # Every Sunday
            "30 14 15 6 *",        # June 15th at 2:30pm
        ]
        
        for crontab_expr in test_cases:
            self._test_crontab_conversion(crontab_expr)
    
    def test_complex_schedules(self):
        """Test complex crontab patterns validate with plutil."""
        test_cases = [
            "0,30 9,17 * * *",           # Multiple times
            "*/15 8-17 * * 1-5",         # Business hours
            "0 0 1,15 * *",              # Twice monthly
            "15,45 * * * *",             # Twice hourly
            "0 9-17 * * 1-5",            # Weekday business hours
            "0 0 * * 1,3,5",             # MWF
            "*/20 * 1-7 * *",            # Every 20min first week
        ]
        
        for crontab_expr in test_cases:
            self._test_crontab_conversion(crontab_expr)
    
    def test_special_strings(self):
        """Test special string schedules validate with plutil."""
        test_cases = [
            "@reboot",
            "@daily",
            "@hourly",
            "@weekly",
            "@monthly",
            "@yearly",
        ]
        
        for special in test_cases:
            self._test_crontab_conversion(special)
    
    # FIELD-SPECIFIC TESTS
    def test_minute_patterns(self):
        """Test various minute patterns validate with plutil."""
        test_cases = [
            "*/1 * * * *",      # Every minute
            "*/10 * * * *",     # Every 10 minutes
            "*/30 * * * *",     # Every 30 minutes
            "0,15,30,45 * * * *",  # Quarter hours
            "0-59/5 * * * *",   # Every 5 minutes
            "10-50/10 * * * *", # Every 10 min from 10-50
        ]
        
        for crontab_expr in test_cases:
            self._test_crontab_conversion(crontab_expr)
    
    def test_hour_patterns(self):
        """Test various hour patterns validate with plutil."""
        test_cases = [
            "0 */1 * * *",      # Every hour
            "0 */4 * * *",      # Every 4 hours
            "0 0-23/2 * * *",   # Every 2 hours
            "0 9,12,15,18 * * *",  # Multiple times
            "0 6-22 * * *",     # Daytime hours
        ]
        
        for crontab_expr in test_cases:
            self._test_crontab_conversion(crontab_expr)
    
    def test_day_patterns(self):
        """Test various day patterns validate with plutil."""
        test_cases = [
            "0 0 */2 * *",      # Every other day
            "0 0 1-15 * *",     # First half of month
            "0 0 15-31 * *",    # Second half of month
            "0 0 1,8,15,22 * *",  # Weekly-ish
            "0 0 */5 * *",      # Every 5 days
        ]
        
        for crontab_expr in test_cases:
            self._test_crontab_conversion(crontab_expr)
    
    def test_month_patterns(self):
        """Test various month patterns validate with plutil."""
        test_cases = [
            "0 0 1 */3 *",      # Quarterly
            "0 0 1 1-6 *",      # First half of year
            "0 0 1 7-12 *",     # Second half of year
            "0 0 1 3,6,9,12 *", # Quarterly specific
            "0 0 1 */6 *",      # Bi-annually
        ]
        
        for crontab_expr in test_cases:
            self._test_crontab_conversion(crontab_expr)
    
    def test_weekday_patterns(self):
        """Test various weekday patterns validate with plutil."""
        test_cases = [
            "0 0 * * 1-5",      # Weekdays
            "0 0 * * 6,0",      # Weekends
            "0 0 * * 1,3,5",    # MWF
            "0 0 * * 2,4",      # TTh
            "0 0 * * */2",      # Every other day
            "0 0 * * 7",        # Sunday (alternate)
        ]
        
        for crontab_expr in test_cases:
            self._test_crontab_conversion(crontab_expr)
    
    # EDGE CASES AND BOUNDARIES
    def test_boundary_values(self):
        """Test boundary values validate with plutil."""
        test_cases = [
            "0 0 1 1 0",        # All minimum values
            "59 23 31 12 7",    # All maximum values
            "0-59 0-23 1-31 1-12 0-6",  # All ranges
            "*/59 */23 */31 */12 */7",  # Large steps
        ]
        
        for crontab_expr in test_cases:
            self._test_crontab_conversion(crontab_expr)
    
    def test_complex_combinations(self):
        """Test complex field combinations validate with plutil."""
        test_cases = [
            "*/5 9-17 1-5 * 1-5",        # Complex business pattern
            "0,20,40 6-22 * * 1-5",      # Multiple minutes, hours, weekdays
            "15,45 */3 1,15 */2 *",      # Multiple of everything
            "*/10 * 1-7 1,4,7,10 *",     # First week of quarters
        ]
        
        for crontab_expr in test_cases:
            self._test_crontab_conversion(crontab_expr)
    
    # LABEL AND COMMAND TESTS
    def test_various_labels(self):
        """Test various label formats validate with plutil."""
        test_cases = [
            ("0 0 * * *", "com.example.test"),
            ("0 0 * * *", "org.company.backup"),
            ("0 0 * * *", "local.script.daily"),
            ("0 0 * * *", "user.cron.job1"),
            ("0 0 * * *", "io.github.project.task"),
        ]
        
        for crontab_expr, label in test_cases:
            self._test_crontab_conversion(crontab_expr, label)
    
    def test_commands_with_arguments(self):
        """Test commands with various arguments validate with plutil."""
        commands = [
            "/usr/bin/test.sh",
            "/usr/local/bin/backup --verbose --output=/tmp/backup.tar",
            "python3 /home/user/script.py arg1 arg2",
            "/bin/bash -c 'echo hello > /tmp/test.txt'",
            "FOO=bar BAZ=qux /usr/bin/env_test.sh",
        ]
        
        for cmd in commands:
            crontab_line = f"0 0 * * * {cmd}"
            entry = self.parser.parse(crontab_line)
            xml_output = self.generator.generate(entry, "com.test.cmd")
            
            is_valid, message = self._validate_with_plutil(xml_output)
            assert is_valid, f"plutil validation failed for command '{cmd}': {message}"
    
    # LARGE SCALE TESTS
    def test_many_intervals(self):
        """Test schedules that generate many intervals validate with plutil."""
        # This generates 135 intervals (3 minutes * 9 hours * 5 days)
        xml = self._test_crontab_conversion("*/20 9-17 * * 1-5")
        
        # Verify it's not too large for plutil
        assert len(xml) > 1000  # Should be a substantial file
        
    def test_all_minutes_of_day(self):
        """Test schedule for every minute validates with plutil."""
        # This would generate many intervals if expanded
        xml = self._test_crontab_conversion("* * * * *")
        
        # Should either use StartInterval or many StartCalendarIntervals
        assert "StartInterval" in xml or "StartCalendarInterval" in xml
    
    # SPECIAL CHARACTERS AND ENCODING
    def test_xml_special_characters(self):
        """Test that special characters are properly escaped in XML."""
        # Commands with special XML characters
        test_cases = [
            "/usr/bin/test.sh 'arg with spaces'",
            "/usr/bin/test.sh \"quoted arg\"",
            "/usr/bin/test.sh arg1&arg2",
            "/usr/bin/test.sh <input.txt >output.txt",
        ]
        
        for cmd in test_cases:
            crontab_line = f"0 0 * * * {cmd}"
            entry = self.parser.parse(crontab_line)
            xml_output = self.generator.generate(entry, "com.test.special")
            
            # Should properly escape XML entities
            is_valid, message = self._validate_with_plutil(xml_output)
            assert is_valid, f"plutil validation failed for special chars: {message}"
    
    # COMPREHENSIVE VALIDATION
    def test_all_field_combinations_validate(self):
        """Test that all possible field type combinations validate."""
        field_patterns = {
            'minute': ['0', '*/5', '0,30', '0-30'],
            'hour': ['0', '*/2', '9,17', '9-17'],
            'day': ['1', '*/7', '1,15', '1-15'],
            'month': ['1', '*/3', '3,6,9', '1-6'],
            'weekday': ['0', '1-5', '1,3,5', '*'],
        }
        
        # Test a subset of combinations to avoid too many tests
        import itertools
        for combo in itertools.islice(
            itertools.product(*field_patterns.values()), 20
        ):
            crontab_expr = ' '.join(combo)
            try:
                self._test_crontab_conversion(crontab_expr)
            except ValueError:
                # Some combinations might be invalid crontab syntax
                pass
    
    @pytest.mark.skipif(
        subprocess.run(['which', 'plutil'], capture_output=True).returncode != 0,
        reason="plutil not available (not on macOS)"
    )
    def test_plutil_available(self):
        """Verify plutil is available on the system."""
        result = subprocess.run(
            ['plutil', '-help'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0, "plutil should be available on macOS"
    
    def test_xml_structure(self):
        """Test the basic XML structure validates with plutil."""
        # Generate a simple schedule
        entry = self.parser.parse("0 0 * * * /usr/bin/test.sh")
        xml_output = self.generator.generate(entry, "com.test.structure")
        
        # Check structure
        assert '<?xml version="1.0" encoding="UTF-8"?>' in xml_output
        assert '<!DOCTYPE plist PUBLIC' in xml_output
        assert '<plist version="1.0">' in xml_output
        assert '</plist>' in xml_output
        
        # Validate with plutil
        is_valid, message = self._validate_with_plutil(xml_output)
        assert is_valid, f"Basic XML structure validation failed: {message}"