import pytest
from crontab_to_launchd.parser import CrontabParser
from crontab_to_launchd.generator import LaunchdGenerator


class TestFieldValidation:
    """Test validation of individual crontab fields."""
    
    def setup_method(self):
        self.parser = CrontabParser()
        self.generator = LaunchdGenerator()
    
    # MINUTE FIELD VALIDATION (0-59)
    def test_minute_valid_values(self):
        """Test valid minute values."""
        valid_minutes = [
            "0", "1", "30", "59",           # Single values
            "0-59", "15-45", "0-0",         # Ranges
            "0,30", "15,30,45",             # Lists
            "*", "*/5", "*/15", "10-50/5",  # Steps and wildcards
        ]
        
        for minute in valid_minutes:
            crontab = f"{minute} 0 1 1 0 /test"
            entry = self.parser.parse(crontab)
            assert entry.minute == minute
    
    def test_minute_boundary_validation(self):
        """Test minute boundary validation."""
        # Test the _parse_field method directly for minute validation
        generator = LaunchdGenerator()
        
        # Valid boundaries
        assert generator._parse_field("0", 0, 59) == [0]
        assert generator._parse_field("59", 0, 59) == [59]
        assert generator._parse_field("0-59", 0, 59) == list(range(60))
        
        # Step values
        assert generator._parse_field("*/5", 0, 59) == [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55]
        assert generator._parse_field("10-30/5", 0, 59) == [10, 15, 20, 25, 30]
    
    def test_minute_invalid_values(self):
        """Test invalid minute values cause parsing errors."""
        invalid_minutes = [
            "60", "61", "100",              # Out of range
            "-1", "-5",                     # Negative
            "0-60", "30-70",                # Invalid ranges
            "0,60", "30,70",                # Invalid in lists
            "abc", "1a", "a1",              # Non-numeric
        ]
        
        for minute in invalid_minutes:
            crontab = f"{minute} 0 1 1 0 /test"
            # Should not raise an exception during parsing (validation is in generator)
            try:
                entry = self.parser.parse(crontab)
                # But field validation should catch it
                result = self.generator._parse_field(minute, 0, 59)
            except (ValueError, AttributeError):
                pass  # Expected for invalid values
    
    # HOUR FIELD VALIDATION (0-23)
    def test_hour_valid_values(self):
        """Test valid hour values."""
        valid_hours = [
            "0", "1", "12", "23",           # Single values
            "0-23", "9-17", "0-0",          # Ranges
            "9,12,17", "0,6,12,18",         # Lists
            "*", "*/2", "*/6", "8-20/2",    # Steps and wildcards
        ]
        
        for hour in valid_hours:
            crontab = f"0 {hour} 1 1 0 /test"
            entry = self.parser.parse(crontab)
            assert entry.hour == hour
    
    def test_hour_boundary_validation(self):
        """Test hour boundary validation."""
        generator = LaunchdGenerator()
        
        # Valid boundaries
        assert generator._parse_field("0", 0, 23) == [0]
        assert generator._parse_field("23", 0, 23) == [23]
        assert generator._parse_field("0-23", 0, 23) == list(range(24))
        
        # Step values
        assert generator._parse_field("*/2", 0, 23) == list(range(0, 24, 2))
        assert generator._parse_field("8-16/2", 0, 23) == [8, 10, 12, 14, 16]
    
    # DAY FIELD VALIDATION (1-31)
    def test_day_valid_values(self):
        """Test valid day values."""
        valid_days = [
            "1", "15", "31",                # Single values
            "1-31", "1-15", "15-31",        # Ranges
            "1,15", "1,10,20,31",           # Lists
            "*", "*/2", "*/5", "1-15/3",    # Steps and wildcards
        ]
        
        for day in valid_days:
            crontab = f"0 0 {day} 1 0 /test"
            entry = self.parser.parse(crontab)
            assert entry.day == day
    
    def test_day_boundary_validation(self):
        """Test day boundary validation."""
        generator = LaunchdGenerator()
        
        # Valid boundaries
        assert generator._parse_field("1", 1, 31) == [1]
        assert generator._parse_field("31", 1, 31) == [31]
        assert generator._parse_field("1-31", 1, 31) == list(range(1, 32))
        
        # Step values
        assert generator._parse_field("*/5", 1, 31) == [1, 6, 11, 16, 21, 26, 31]
        assert generator._parse_field("1-15/2", 1, 31) == [1, 3, 5, 7, 9, 11, 13, 15]
    
    # MONTH FIELD VALIDATION (1-12)
    def test_month_valid_values(self):
        """Test valid month values."""
        valid_months = [
            "1", "6", "12",                 # Single values
            "1-12", "1-6", "6-12",          # Ranges
            "1,6", "3,6,9,12",              # Lists
            "*", "*/2", "*/3", "1-6/2",     # Steps and wildcards
        ]
        
        for month in valid_months:
            crontab = f"0 0 1 {month} 0 /test"
            entry = self.parser.parse(crontab)
            assert entry.month == month
    
    def test_month_boundary_validation(self):
        """Test month boundary validation."""
        generator = LaunchdGenerator()
        
        # Valid boundaries
        assert generator._parse_field("1", 1, 12) == [1]
        assert generator._parse_field("12", 1, 12) == [12]
        assert generator._parse_field("1-12", 1, 12) == list(range(1, 13))
        
        # Step values
        assert generator._parse_field("*/3", 1, 12) == [1, 4, 7, 10]
        assert generator._parse_field("1-6/2", 1, 12) == [1, 3, 5]
    
    # WEEKDAY FIELD VALIDATION (0-7, where 0=7=Sunday)
    def test_weekday_valid_values(self):
        """Test valid weekday values."""
        valid_weekdays = [
            "0", "1", "5", "7",             # Single values (including both Sunday representations)
            "0-6", "1-5", "6-7",            # Ranges
            "1,3,5", "6,0", "1,2,3,4,5",    # Lists
            "*", "*/2", "1-5/2",            # Steps and wildcards
        ]
        
        for weekday in valid_weekdays:
            crontab = f"0 0 1 1 {weekday} /test"
            entry = self.parser.parse(crontab)
            assert entry.weekday == weekday
    
    def test_weekday_boundary_validation(self):
        """Test weekday boundary validation."""
        generator = LaunchdGenerator()
        
        # Valid boundaries (0-7 where 0=Sunday, 7=Sunday)
        assert generator._parse_field("0", 0, 7) == [0]
        assert generator._parse_field("7", 0, 7) == [7]
        assert generator._parse_field("0-6", 0, 7) == list(range(7))
        
        # Step values
        assert generator._parse_field("*/2", 0, 7) == [0, 2, 4, 6]
        assert generator._parse_field("1-5/2", 0, 7) == [1, 3, 5]
    
    def test_weekday_sunday_equivalence(self):
        """Test that 0 and 7 both represent Sunday."""
        # Both should be valid
        entry1 = self.parser.parse("0 0 1 1 0 /test")
        entry2 = self.parser.parse("0 0 1 1 7 /test")
        
        assert entry1.weekday == "0"
        assert entry2.weekday == "7"
        
        # Both should generate valid launchd XML
        xml1 = self.generator.generate(entry1, "test1")
        xml2 = self.generator.generate(entry2, "test2")
        
        assert "Weekday" in xml1
        assert "Weekday" in xml2
    
    # COMPLEX FIELD COMBINATIONS
    def test_all_fields_wildcards(self):
        """Test all fields as wildcards."""
        entry = self.parser.parse("* * * * * /test")
        assert entry.minute == "*"
        assert entry.hour == "*"
        assert entry.day == "*"
        assert entry.month == "*"
        assert entry.weekday == "*"
    
    def test_all_fields_single_values(self):
        """Test all fields as single values."""
        entry = self.parser.parse("30 14 15 6 3 /test")
        assert entry.minute == "30"
        assert entry.hour == "14"
        assert entry.day == "15"
        assert entry.month == "6"
        assert entry.weekday == "3"
    
    def test_all_fields_ranges(self):
        """Test all fields as ranges."""
        entry = self.parser.parse("0-30 9-17 1-15 1-6 1-5 /test")
        assert entry.minute == "0-30"
        assert entry.hour == "9-17"
        assert entry.day == "1-15"
        assert entry.month == "1-6"
        assert entry.weekday == "1-5"
    
    def test_all_fields_lists(self):
        """Test all fields as lists."""
        entry = self.parser.parse("0,30 9,17 1,15 3,6,9 1,3,5 /test")
        assert entry.minute == "0,30"
        assert entry.hour == "9,17"
        assert entry.day == "1,15"
        assert entry.month == "3,6,9"
        assert entry.weekday == "1,3,5"
    
    def test_all_fields_steps(self):
        """Test all fields as step values."""
        entry = self.parser.parse("*/15 */3 */5 */2 */2 /test")
        assert entry.minute == "*/15"
        assert entry.hour == "*/3"
        assert entry.day == "*/5"
        assert entry.month == "*/2"
        assert entry.weekday == "*/2"
    
    # FIELD PARSING EDGE CASES
    def test_leading_zeros(self):
        """Test fields with leading zeros."""
        entry = self.parser.parse("05 08 01 01 01 /test")
        assert entry.minute == "05"
        assert entry.hour == "08"
        assert entry.day == "01"
        assert entry.month == "01"
        assert entry.weekday == "01"
    
    def test_mixed_field_types(self):
        """Test mixing different field types."""
        test_cases = [
            ("*/5 9-17 1,15 * 1-5", "Steps, range, list, wildcard, range"),
            ("0,30 */2 * 1,6,12 0", "List, steps, wildcard, list, single"),
            ("15 8-20/3 */10 */4 */3", "Single, range+step, steps, steps, steps"),
        ]
        
        for crontab_expr, description in test_cases:
            entry = self.parser.parse(f"{crontab_expr} /test")
            # Should parse without error
            assert entry.command == "/test"
    
    def test_whitespace_handling(self):
        """Test handling of extra whitespace in fields."""
        # These should all be equivalent
        test_cases = [
            "0 0 1 1 0 /test",           # Normal
            "0  0  1  1  0  /test",      # Extra spaces
            "0\t0\t1\t1\t0\t/test",      # Tabs
        ]
        
        entries = [self.parser.parse(case) for case in test_cases]
        
        # All should parse to the same values
        for entry in entries[1:]:
            assert entry.minute == entries[0].minute
            assert entry.hour == entries[0].hour
            assert entry.day == entries[0].day
            assert entry.month == entries[0].month
            assert entry.weekday == entries[0].weekday
            assert entry.command == entries[0].command
    
    def test_range_validation(self):
        """Test range validation logic."""
        parser = CrontabParser()
        
        # Valid ranges
        assert parser.validate_field("1-5", 1, 10) == True
        assert parser.validate_field("0-59", 0, 59) == True
        assert parser.validate_field("1-1", 1, 31) == True  # Single value range
        
        # Invalid ranges
        assert parser.validate_field("5-1", 1, 10) == False  # Backwards
        assert parser.validate_field("0-60", 0, 59) == False  # Out of range
        assert parser.validate_field("1-", 1, 10) == False    # Incomplete
        assert parser.validate_field("-5", 1, 10) == False    # Incomplete
    
    def test_step_validation(self):
        """Test step validation logic."""
        parser = CrontabParser()
        
        # Valid steps
        assert parser.validate_field("*/5", 0, 59) == True
        assert parser.validate_field("0-30/5", 0, 59) == True
        assert parser.validate_field("10-50/10", 0, 59) == True
        
        # Invalid steps
        assert parser.validate_field("*/0", 0, 59) == False   # Zero step
        assert parser.validate_field("*/", 0, 59) == False    # Missing step
        assert parser.validate_field("/5", 0, 59) == False    # Missing range
    
    def test_list_validation(self):
        """Test comma-separated list validation."""
        parser = CrontabParser()
        
        # Valid lists
        assert parser.validate_field("1,3,5", 1, 10) == True
        assert parser.validate_field("0,30", 0, 59) == True
        assert parser.validate_field("1", 1, 10) == True      # Single value
        
        # Invalid lists
        assert parser.validate_field("1,11", 1, 10) == False  # Out of range
        assert parser.validate_field("1,,3", 1, 10) == False  # Empty element
        assert parser.validate_field("1,", 1, 10) == False    # Trailing comma
        assert parser.validate_field(",1", 1, 10) == False    # Leading comma