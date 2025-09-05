import pytest
import xml.etree.ElementTree as ET
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from crontab_to_launchd.parser import CrontabEntry
from crontab_to_launchd.generator import LaunchdGenerator


class TestLaunchdGenerator:
    def test_generate_daily_job(self):
        entry = CrontabEntry(
            minute="0",
            hour="2",
            day="*",
            month="*",
            weekday="*",
            command="/usr/bin/backup.sh"
        )
        
        generator = LaunchdGenerator()
        xml_string = generator.generate(entry, "com.example.backup")
        
        root = ET.fromstring(xml_string)
        assert root.tag == "plist"
        assert root.get("version") == "1.0"
        
        dict_elem = root.find("dict")
        assert dict_elem is not None
        
        # Check Label
        label_idx = list(dict_elem).index([e for e in dict_elem if e.text == "Label"][0])
        assert dict_elem[label_idx + 1].text == "com.example.backup"
        
        # Check ProgramArguments
        prog_args_idx = list(dict_elem).index([e for e in dict_elem if e.text == "ProgramArguments"][0])
        prog_array = dict_elem[prog_args_idx + 1]
        assert prog_array.tag == "array"
        assert prog_array[0].text == "/bin/sh"
        assert prog_array[1].text == "-c"
        assert prog_array[2].text == "/usr/bin/backup.sh"
    
    def test_generate_every_5_minutes(self):
        entry = CrontabEntry(
            minute="*/5",
            hour="*",
            day="*",
            month="*",
            weekday="*",
            command="/usr/bin/check.sh"
        )
        
        generator = LaunchdGenerator()
        xml_string = generator.generate(entry, "com.example.check")
        
        root = ET.fromstring(xml_string)
        dict_elem = root.find("dict")
        
        # Should use StartInterval for repeating jobs
        interval_idx = list(dict_elem).index([e for e in dict_elem if e.text == "StartInterval"][0])
        assert dict_elem[interval_idx + 1].text == "300"  # 5 minutes = 300 seconds
    
    def test_generate_specific_time(self):
        entry = CrontabEntry(
            minute="30",
            hour="9",
            day="*",
            month="*",
            weekday="*",
            command="/usr/bin/morning.sh"
        )
        
        generator = LaunchdGenerator()
        xml_string = generator.generate(entry, "com.example.morning")
        
        root = ET.fromstring(xml_string)
        dict_elem = root.find("dict")
        
        # Should use StartCalendarInterval
        cal_idx = list(dict_elem).index([e for e in dict_elem if e.text == "StartCalendarInterval"][0])
        cal_dict = dict_elem[cal_idx + 1]
        
        # Find Hour and Minute in the calendar interval
        hour_idx = list(cal_dict).index([e for e in cal_dict if e.text == "Hour"][0])
        assert cal_dict[hour_idx + 1].text == "9"
        
        minute_idx = list(cal_dict).index([e for e in cal_dict if e.text == "Minute"][0])
        assert cal_dict[minute_idx + 1].text == "30"
    
    def test_generate_weekday_job(self):
        entry = CrontabEntry(
            minute="0",
            hour="8",
            day="*",
            month="*",
            weekday="1-5",
            command="/usr/bin/weekday.sh"
        )
        
        generator = LaunchdGenerator()
        xml_string = generator.generate(entry, "com.example.weekday")
        
        root = ET.fromstring(xml_string)
        dict_elem = root.find("dict")
        
        # Should use StartCalendarInterval with Weekday
        cal_idx = list(dict_elem).index([e for e in dict_elem if e.text == "StartCalendarInterval"][0])
        cal_array = dict_elem[cal_idx + 1]
        assert cal_array.tag == "array"
        
        # Should have 5 entries for Monday-Friday (1-5)
        assert len(cal_array) == 5
        
        for i, cal_dict in enumerate(cal_array):
            weekday_idx = list(cal_dict).index([e for e in cal_dict if e.text == "Weekday"][0])
            assert cal_dict[weekday_idx + 1].text == str(i + 1)
    
    def test_generate_special_reboot(self):
        entry = CrontabEntry(special="@reboot", command="/usr/bin/startup.sh")
        
        generator = LaunchdGenerator()
        xml_string = generator.generate(entry, "com.example.startup")
        
        root = ET.fromstring(xml_string)
        dict_elem = root.find("dict")
        
        # Should use RunAtLoad for @reboot
        load_idx = list(dict_elem).index([e for e in dict_elem if e.text == "RunAtLoad"][0])
        assert dict_elem[load_idx + 1].tag == "true"
    
    def test_generate_special_daily(self):
        entry = CrontabEntry(special="@daily", command="/usr/bin/daily.sh")
        
        generator = LaunchdGenerator()
        xml_string = generator.generate(entry, "com.example.daily")
        
        root = ET.fromstring(xml_string)
        dict_elem = root.find("dict")
        
        # Should use StartCalendarInterval with hour 0, minute 0
        cal_idx = list(dict_elem).index([e for e in dict_elem if e.text == "StartCalendarInterval"][0])
        cal_dict = dict_elem[cal_idx + 1]
        
        hour_idx = list(cal_dict).index([e for e in cal_dict if e.text == "Hour"][0])
        assert cal_dict[hour_idx + 1].text == "0"
        
        minute_idx = list(cal_dict).index([e for e in cal_dict if e.text == "Minute"][0])
        assert cal_dict[minute_idx + 1].text == "0"
    
    def test_generate_with_environment(self):
        entry = CrontabEntry(
            minute="0",
            hour="0",
            day="*",
            month="*",
            weekday="*",
            command="FOO=bar BAZ=qux /usr/bin/script.sh arg1 arg2"
        )
        
        generator = LaunchdGenerator()
        xml_string = generator.generate(entry, "com.example.env")
        
        root = ET.fromstring(xml_string)
        dict_elem = root.find("dict")
        
        # Should have EnvironmentVariables
        env_idx = list(dict_elem).index([e for e in dict_elem if e.text == "EnvironmentVariables"][0])
        env_dict = dict_elem[env_idx + 1]
        
        foo_idx = list(env_dict).index([e for e in env_dict if e.text == "FOO"][0])
        assert env_dict[foo_idx + 1].text == "bar"
        
        baz_idx = list(env_dict).index([e for e in env_dict if e.text == "BAZ"][0])
        assert env_dict[baz_idx + 1].text == "qux"