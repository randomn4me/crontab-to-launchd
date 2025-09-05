import pytest
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from crontab_to_launchd.parser import CrontabParser, CrontabEntry


class TestCrontabParser:
    def test_parse_simple_daily(self):
        parser = CrontabParser()
        entry = parser.parse("0 2 * * * /usr/bin/backup.sh")
        
        assert entry.minute == "0"
        assert entry.hour == "2"
        assert entry.day == "*"
        assert entry.month == "*"
        assert entry.weekday == "*"
        assert entry.command == "/usr/bin/backup.sh"
    
    def test_parse_every_5_minutes(self):
        parser = CrontabParser()
        entry = parser.parse("*/5 * * * * /usr/bin/check.sh")
        
        assert entry.minute == "*/5"
        assert entry.hour == "*"
        assert entry.command == "/usr/bin/check.sh"
    
    def test_parse_specific_days(self):
        parser = CrontabParser()
        entry = parser.parse("0 8 * * 1-5 /usr/bin/weekday.sh")
        
        assert entry.minute == "0"
        assert entry.hour == "8"
        assert entry.weekday == "1-5"
        assert entry.command == "/usr/bin/weekday.sh"
    
    def test_parse_multiple_hours(self):
        parser = CrontabParser()
        entry = parser.parse("30 9,12,15 * * * /usr/bin/thrice.sh")
        
        assert entry.minute == "30"
        assert entry.hour == "9,12,15"
        assert entry.command == "/usr/bin/thrice.sh"
    
    def test_parse_with_environment_variable(self):
        parser = CrontabParser()
        entry = parser.parse("0 0 * * * FOO=bar /usr/bin/script.sh")
        
        assert entry.command == "FOO=bar /usr/bin/script.sh"
    
    def test_parse_special_strings(self):
        parser = CrontabParser()
        
        entry = parser.parse("@daily /usr/bin/daily.sh")
        assert entry.special == "@daily"
        assert entry.command == "/usr/bin/daily.sh"
        
        entry = parser.parse("@reboot /usr/bin/startup.sh")
        assert entry.special == "@reboot"
        assert entry.command == "/usr/bin/startup.sh"
        
        entry = parser.parse("@hourly /usr/bin/hourly.sh")
        assert entry.special == "@hourly"
        assert entry.command == "/usr/bin/hourly.sh"
    
    def test_invalid_crontab(self):
        parser = CrontabParser()
        
        with pytest.raises(ValueError):
            parser.parse("invalid crontab")
        
        with pytest.raises(ValueError):
            parser.parse("* * * *")  # Missing field
        
        with pytest.raises(ValueError):
            parser.parse("")  # Empty string