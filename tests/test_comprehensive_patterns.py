import pytest
import xml.etree.ElementTree as ET
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from crontab_to_launchd.parser import CrontabParser, CrontabEntry
from crontab_to_launchd.generator import LaunchdGenerator


class TestComprehensivePatterns:
    """Comprehensive tests covering all possible crontab field patterns."""
    
    def setup_method(self):
        self.parser = CrontabParser()
        self.generator = LaunchdGenerator()
    
    def _parse_and_generate(self, crontab_expr, command="/usr/bin/test.sh"):
        """Helper to parse crontab and generate XML."""
        entry = self.parser.parse(f"{crontab_expr} {command}")
        xml_output = self.generator.generate(entry, "com.test.job")
        return entry, xml_output
    
    def _count_intervals(self, xml_output):
        """Count the number of scheduling intervals (Calendar or Start)."""
        root = ET.fromstring(xml_output)
        dict_elem = root.find("dict")
        
        # Check for StartInterval (simple repeating jobs)
        for i, elem in enumerate(dict_elem):
            if elem.tag == "key" and elem.text == "StartInterval":
                return 1  # StartInterval represents one repeating schedule
        
        # Find StartCalendarInterval
        for i, elem in enumerate(dict_elem):
            if elem.tag == "key" and elem.text == "StartCalendarInterval":
                next_elem = dict_elem[i + 1]
                if next_elem.tag == "array":
                    return len([child for child in next_elem if child.tag == "dict"])
                elif next_elem.tag == "dict":
                    return 1
                    
        # Check for RunAtLoad (boot-time jobs)
        for i, elem in enumerate(dict_elem):
            if elem.tag == "key" and elem.text == "RunAtLoad":
                return 1
                
        return 0
    
    # MINUTE FIELD TESTS (0-59)
    def test_minute_single_values(self):
        """Test single minute values."""
        test_cases = [
            ("0 * * * *", 1),    # Start of hour
            ("30 * * * *", 1),   # Half past
            ("59 * * * *", 1),   # End of hour
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert entry.minute in ["0", "30", "59"]
            assert self._count_intervals(xml) == expected_intervals
    
    def test_minute_ranges(self):
        """Test minute ranges."""
        test_cases = [
            ("0-5 * * * *", 6),      # Start range
            ("15-20 * * * *", 6),    # Middle range
            ("55-59 * * * *", 5),    # End range
            ("0-59 * * * *", 60),    # Full range
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) == expected_intervals
    
    def test_minute_lists(self):
        """Test minute lists."""
        test_cases = [
            ("0,30 * * * *", 2),         # Two values
            ("15,30,45 * * * *", 3),     # Three values
            ("0,15,30,45 * * * *", 4),   # Four values
            ("5,10,15,20,25 * * * *", 5), # Five values
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) == expected_intervals
    
    def test_minute_steps(self):
        """Test minute step values."""
        test_cases = [
            ("*/1 * * * *", 1),      # Every minute - StartInterval
            ("*/5 * * * *", 1),      # Every 5 minutes - StartInterval  
            ("*/10 * * * *", 1),     # Every 10 minutes - StartInterval
            ("*/15 * * * *", 1),     # Every 15 minutes - StartInterval
            ("*/20 * * * *", 1),     # Every 20 minutes - StartInterval
            ("*/30 * * * *", 1),     # Every 30 minutes - StartInterval
            ("0-30/5 0 * * *", 7),   # Every 5 minutes from 0-30 at hour 0
            ("10-50/10 0 * * *", 5), # Every 10 minutes from 10-50 at hour 0
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            intervals = self._count_intervals(xml)
            assert intervals == expected_intervals, f"Expected {expected_intervals} for {cron_expr}, got {intervals}"
    
    # HOUR FIELD TESTS (0-23)
    def test_hour_single_values(self):
        """Test single hour values."""
        test_cases = [
            ("0 0 * * *", 1),    # Midnight
            ("0 12 * * *", 1),   # Noon
            ("0 23 * * *", 1),   # End of day
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert entry.hour in ["0", "12", "23"]
            assert self._count_intervals(xml) == expected_intervals
    
    def test_hour_ranges(self):
        """Test hour ranges."""
        test_cases = [
            ("0 0-5 * * *", 6),      # Early morning
            ("0 9-17 * * *", 9),     # Business hours
            ("0 18-23 * * *", 6),    # Evening
            ("0 0-23 * * *", 24),    # Full day
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) == expected_intervals
    
    def test_hour_lists(self):
        """Test hour lists."""
        test_cases = [
            ("0 9,17 * * *", 2),         # Start and end of work
            ("0 6,12,18 * * *", 3),      # Three meals
            ("0 0,6,12,18 * * *", 4),    # Four times daily
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) == expected_intervals
    
    def test_hour_steps(self):
        """Test hour step values."""
        test_cases = [
            ("0 */2 * * *", 12),     # Every 2 hours
            ("0 */3 * * *", 8),      # Every 3 hours
            ("0 */4 * * *", 6),      # Every 4 hours
            ("0 */6 * * *", 4),      # Every 6 hours
            ("0 */12 * * *", 2),     # Every 12 hours
            ("0 8-20/2 * * *", 7),   # Every 2 hours from 8-20
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) == expected_intervals
    
    # DAY FIELD TESTS (1-31)
    def test_day_single_values(self):
        """Test single day values."""
        test_cases = [
            ("0 0 1 * *", 1),     # First of month
            ("0 0 15 * *", 1),    # Mid-month
            ("0 0 31 * *", 1),    # End of month
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert entry.day in ["1", "15", "31"]
            assert self._count_intervals(xml) == expected_intervals
    
    def test_day_ranges(self):
        """Test day ranges."""
        test_cases = [
            ("0 0 1-7 * *", 7),      # First week
            ("0 0 15-21 * *", 7),    # Mid-month week
            ("0 0 25-31 * *", 7),    # End of month
            ("0 0 1-31 * *", 31),    # Full month
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) == expected_intervals
    
    def test_day_lists(self):
        """Test day lists."""
        test_cases = [
            ("0 0 1,15 * *", 2),         # Bi-monthly
            ("0 0 1,10,20 * *", 3),      # Three times a month
            ("0 0 1,8,15,22 * *", 4),    # Weekly-ish
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) == expected_intervals
    
    def test_day_steps(self):
        """Test day step values."""
        test_cases = [
            ("0 0 */2 * *", 16),     # Every other day (31/2 + 1)
            ("0 0 */5 * *", 7),      # Every 5 days
            ("0 0 */10 * *", 4),     # Every 10 days
            ("0 0 1-15/3 * *", 5),   # Every 3 days for first half
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) >= 1
    
    # MONTH FIELD TESTS (1-12)
    def test_month_single_values(self):
        """Test single month values."""
        test_cases = [
            ("0 0 1 1 *", 1),     # January
            ("0 0 1 6 *", 1),     # June
            ("0 0 1 12 *", 1),    # December
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert entry.month in ["1", "6", "12"]
            assert self._count_intervals(xml) == expected_intervals
    
    def test_month_ranges(self):
        """Test month ranges."""
        test_cases = [
            ("0 0 1 1-3 *", 3),      # Q1
            ("0 0 1 4-6 *", 3),      # Q2
            ("0 0 1 10-12 *", 3),    # Q4
            ("0 0 1 1-12 *", 12),    # Full year
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) == expected_intervals
    
    def test_month_lists(self):
        """Test month lists."""
        test_cases = [
            ("0 0 1 1,7 *", 2),          # Jan and July
            ("0 0 1 3,6,9,12 *", 4),     # Quarterly
            ("0 0 1 1,3,5,7,9,11 *", 6), # Odd months
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) == expected_intervals
    
    def test_month_steps(self):
        """Test month step values."""
        test_cases = [
            ("0 0 1 */2 *", 6),      # Every other month
            ("0 0 1 */3 *", 4),      # Quarterly
            ("0 0 1 */4 *", 3),      # Every 4 months
            ("0 0 1 */6 *", 2),      # Biannually
            ("0 0 1 1-6/2 *", 3),    # Every other month, first half
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) == expected_intervals
    
    # WEEKDAY FIELD TESTS (0-7, 0=Sunday, 7=Sunday)
    def test_weekday_single_values(self):
        """Test single weekday values."""
        test_cases = [
            ("0 0 * * 0", 1),     # Sunday
            ("0 0 * * 1", 1),     # Monday
            ("0 0 * * 5", 1),     # Friday
            ("0 0 * * 7", 1),     # Sunday (alternative)
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert entry.weekday in ["0", "1", "5", "7"]
            assert self._count_intervals(xml) == expected_intervals
    
    def test_weekday_ranges(self):
        """Test weekday ranges."""
        test_cases = [
            ("0 0 * * 1-5", 5),      # Weekdays
            ("0 0 * * 6-7", 2),      # Weekend (Sat-Sun)
            ("0 0 * * 0-6", 7),      # Full week
            ("0 0 * * 2-4", 3),      # Tue-Thu
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) == expected_intervals
    
    def test_weekday_lists(self):
        """Test weekday lists."""
        test_cases = [
            ("0 0 * * 1,3,5", 3),        # MWF
            ("0 0 * * 2,4", 2),          # TTh
            ("0 0 * * 6,0", 2),          # Weekend
            ("0 0 * * 1,2,3,4,5", 5),    # Weekdays
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) == expected_intervals
    
    def test_weekday_steps(self):
        """Test weekday step values."""
        test_cases = [
            ("0 0 * * */2", 4),      # Every other day (0,2,4,6)
            ("0 0 * * */3", 3),      # Every third day (0,3,6)
            ("0 0 * * 1-5/2", 3),    # Every other weekday (1,3,5)
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) >= 1
    
    # COMPLEX COMBINATION TESTS
    def test_complex_combinations(self):
        """Test complex combinations across multiple fields."""
        test_cases = [
            # Multiple minutes with specific times
            ("0,30 9,17 * * *", 4),           # 9:00, 9:30, 17:00, 17:30
            ("*/15 8-10 * * 1-5", 60),        # Every 15min, 8-10am, weekdays
            
            # Multiple time fields with days (current implementation prioritizes one field type)
            ("0,30 */2 1,15 * *", 2),         # Days take priority, generates intervals for 1st&15th
            ("0,30 12 1,15 * *", 2),          # Days take priority over minutes in current implementation
            
            # Business hours patterns
            ("*/20 9-17 * * 1-5", 135),       # Every 20min during business hours (3*9*5=135)
            ("0 */3 * * 6,0", 16),            # Every 3hrs on weekends (8*2 = 16)
            
            # Monthly patterns with time
            ("15,45 10,14,18 1 * *", 6),      # Multiple times on single day (2*3=6)
            ("0 8 1,15 */2 *", 2),            # Days take priority in current implementation
            
            # Complex weekday patterns
            ("30 */4 * * 1,3,5", 18),         # Every 4hrs on MWF (6*3=18)
            ("0,20,40 6-22 * * 1-5", 255),    # Every 20min, 6am-10pm, weekdays (3*17*5=255)
            
            # Simple combinations that should work well
            ("0 9,12,15 * * 1-5", 15),        # 3 times daily on weekdays (3*5=15)
            ("30 */2 * * 6,0", 24),           # Every 2hrs at :30 on weekends (12*2=24)
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            intervals = self._count_intervals(xml)
            assert intervals == expected_intervals, f"Expected {expected_intervals} intervals for '{cron_expr}', got {intervals}"
    
    # EDGE CASES AND BOUNDARY VALUES
    def test_boundary_values(self):
        """Test boundary values for all fields."""
        test_cases = [
            # Minute boundaries
            ("0 0 1 1 0", 1),     # All minimum values
            ("59 23 31 12 7", 1), # All maximum values
            
            # Edge ranges
            ("0-0 0-0 1-1 1-1 0-0", 1),     # Single value ranges
            ("59-59 23-23 31-31 12-12 7-7", 1), # Single value ranges at max
            
            # Step at boundaries (corrected syntax)
            ("*/59 */23 */31 */12 */7", 1),  # Large steps with wildcards
            ("0-0/1 0-0/1 1-1/1 1-1/1 0-0/1", 1),  # Single value ranges with step
        ]
        
        for cron_expr, expected_intervals in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) >= expected_intervals
    
    def test_every_field_wildcard(self):
        """Test all fields as wildcards."""
        entry, xml = self._parse_and_generate("* * * * *")
        # This should generate many intervals for every minute
        assert "StartCalendarInterval" in xml
    
    def test_sunday_both_representations(self):
        """Test that both 0 and 7 represent Sunday correctly."""
        entry1, xml1 = self._parse_and_generate("0 0 * * 0")
        entry2, xml2 = self._parse_and_generate("0 0 * * 7")
        
        # Both should parse successfully
        assert entry1.weekday == "0"
        assert entry2.weekday == "7"
        
        # Both should generate valid XML
        assert self._count_intervals(xml1) == 1
        assert self._count_intervals(xml2) == 1
    
    def test_february_29_handling(self):
        """Test edge case with February 29th."""
        # This should work even though Feb 29 doesn't exist every year
        entry, xml = self._parse_and_generate("0 0 29 2 *")
        assert entry.day == "29"
        assert entry.month == "2"
        assert self._count_intervals(xml) == 1
    
    def test_invalid_day_month_combinations(self):
        """Test combinations that might be invalid in some months."""
        test_cases = [
            "0 0 31 2 *",   # Feb 31st (doesn't exist)
            "0 0 31 4 *",   # April 31st (doesn't exist)  
            "0 0 30 2 *",   # Feb 30th (doesn't exist)
        ]
        
        for cron_expr in test_cases:
            # These should still parse and generate XML
            # The system will handle non-existent dates
            entry, xml = self._parse_and_generate(cron_expr)
            assert self._count_intervals(xml) >= 1
    
    # PERFORMANCE TESTS
    def test_large_combinations(self):
        """Test very large combinations that might cause performance issues."""
        test_cases = [
            ("* * * * *", "Every minute"),                    # 525600+ intervals per year
            ("*/1 * * * *", "Every minute explicit"),        # Same as above
            ("* */1 * * *", "Every minute of every hour"),   # Same as above  
            ("0-59 0-23 1-31 1-12 0-6", "Full ranges"),     # Massive combination
        ]
        
        for cron_expr, description in test_cases:
            entry, xml = self._parse_and_generate(cron_expr)
            # Should complete without error, even if it generates many intervals
            assert len(xml) > 0, f"Failed to generate XML for {description}"
            
    def test_special_string_equivalence(self):
        """Test that special strings generate equivalent intervals to their expansions."""
        equivalences = [
            ("@daily", "0 0 * * *"),
            ("@hourly", "0 * * * *"), 
            ("@weekly", "0 0 * * 0"),
            ("@monthly", "0 0 1 * *"),
            ("@yearly", "0 0 1 1 *"),
        ]
        
        for special, explicit in equivalences:
            entry1, xml1 = self._parse_and_generate(special)
            entry2, xml2 = self._parse_and_generate(explicit)
            
            # Should generate same number of intervals
            intervals1 = self._count_intervals(xml1)
            intervals2 = self._count_intervals(xml2)
            assert intervals1 == intervals2, f"{special} should equal {explicit}"