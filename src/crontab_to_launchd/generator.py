import xml.etree.ElementTree as ET
import xml.dom.minidom as minidom
import re
from typing import List, Dict, Any, Optional
from .parser import CrontabEntry


class LaunchdGenerator:
    def generate(self, entry: CrontabEntry, label: str) -> str:
        """Generate a launchd plist XML from a crontab entry."""
        plist = ET.Element("plist", version="1.0")
        dict_elem = ET.SubElement(plist, "dict")
        
        # Add Label
        self._add_key_value(dict_elem, "Label", "string", label)
        
        # Parse command and environment variables
        env_vars, program_args = self._parse_command(entry.command)
        
        # Add ProgramArguments
        self._add_key_array(dict_elem, "ProgramArguments", program_args)
        
        # Add EnvironmentVariables if present
        if env_vars:
            self._add_key_dict(dict_elem, "EnvironmentVariables", env_vars)
        
        # Handle special cases
        if entry.special == "@reboot":
            ET.SubElement(dict_elem, "key").text = "RunAtLoad"
            ET.SubElement(dict_elem, "true")
        elif entry.special in ["@daily", "@midnight"]:
            self._add_calendar_interval(dict_elem, "0", "0", "*", "*", "*")
        elif entry.special == "@hourly":
            self._add_calendar_interval(dict_elem, "0", "*", "*", "*", "*")
        elif entry.special == "@weekly":
            self._add_calendar_interval(dict_elem, "0", "0", "*", "*", "0")
        elif entry.special == "@monthly":
            self._add_calendar_interval(dict_elem, "0", "0", "1", "*", "*")
        elif entry.special in ["@yearly", "@annually"]:
            self._add_calendar_interval(dict_elem, "0", "0", "1", "1", "*")
        elif self._is_interval_job(entry):
            # Handle jobs that run at regular intervals
            interval = self._calculate_interval(entry)
            if interval:
                self._add_key_value(dict_elem, "StartInterval", "integer", str(interval))
        else:
            # Handle calendar-based scheduling
            self._add_calendar_interval(
                dict_elem,
                entry.minute,
                entry.hour,
                entry.day,
                entry.month,
                entry.weekday
            )
        
        # Convert to string with proper formatting
        return self._prettify_xml(plist)
    
    def _add_key_value(self, parent: ET.Element, key: str, value_type: str, value: str):
        """Add a key-value pair to the plist dict."""
        ET.SubElement(parent, "key").text = key
        if value_type == "string":
            ET.SubElement(parent, "string").text = value
        elif value_type == "integer":
            ET.SubElement(parent, "integer").text = value
        elif value_type == "true":
            ET.SubElement(parent, "true")
        elif value_type == "false":
            ET.SubElement(parent, "false")
    
    def _add_key_array(self, parent: ET.Element, key: str, values: List[str]):
        """Add a key-array pair to the plist dict."""
        ET.SubElement(parent, "key").text = key
        array = ET.SubElement(parent, "array")
        for value in values:
            ET.SubElement(array, "string").text = value
    
    def _add_key_dict(self, parent: ET.Element, key: str, values: Dict[str, str]):
        """Add a key-dict pair to the plist dict."""
        ET.SubElement(parent, "key").text = key
        dict_elem = ET.SubElement(parent, "dict")
        for k, v in values.items():
            self._add_key_value(dict_elem, k, "string", v)
    
    def _parse_command(self, command: str) -> tuple[Dict[str, str], List[str]]:
        """Parse command to extract environment variables and program arguments."""
        env_vars = {}
        
        # Extract environment variables (FOO=bar BAZ=qux command args)
        env_pattern = r'^((?:\w+=\S+\s+)*)'
        match = re.match(env_pattern, command)
        
        if match and match.group(1):
            env_part = match.group(1)
            command = command[len(env_part):].strip()
            
            # Parse environment variables
            for env_assignment in env_part.strip().split():
                if "=" in env_assignment:
                    key, value = env_assignment.split("=", 1)
                    env_vars[key] = value
        
        # Create program arguments
        # Use /bin/sh -c to handle complex commands
        program_args = ["/bin/sh", "-c", command]
        
        return env_vars, program_args
    
    def _is_interval_job(self, entry: CrontabEntry) -> bool:
        """Check if this is a simple interval job (e.g., every 5 minutes)."""
        if entry.minute and entry.minute.startswith("*/"):
            # Check if other fields are wildcards
            return (entry.hour == "*" and entry.day == "*" and 
                   entry.month == "*" and entry.weekday == "*")
        return False
    
    def _calculate_interval(self, entry: CrontabEntry) -> Optional[int]:
        """Calculate interval in seconds for simple interval jobs."""
        if entry.minute and entry.minute.startswith("*/"):
            try:
                minutes = int(entry.minute[2:])
                return minutes * 60
            except ValueError:
                pass
        return None
    
    def _add_calendar_interval(self, parent: ET.Element, minute: str, hour: str, 
                              day: str, month: str, weekday: str):
        """Add StartCalendarInterval to the plist."""
        ET.SubElement(parent, "key").text = "StartCalendarInterval"
        
        # Handle multiple values and ranges
        intervals = self._expand_calendar_intervals(minute, hour, day, month, weekday)
        
        if len(intervals) == 1:
            # Single interval - add dict directly
            self._add_calendar_dict(parent, intervals[0])
        else:
            # Multiple intervals - add array of dicts
            array = ET.SubElement(parent, "array")
            for interval in intervals:
                self._add_calendar_dict(array, interval)
    
    def _expand_calendar_intervals(self, minute: str, hour: str, day: str, 
                                  month: str, weekday: str) -> List[Dict[str, Any]]:
        """Expand cron fields into calendar intervals."""
        intervals = []
        
        # Parse each field
        minutes = self._parse_field(minute, 0, 59)
        hours = self._parse_field(hour, 0, 23)
        days = self._parse_field(day, 1, 31)
        months = self._parse_field(month, 1, 12)
        weekdays = self._parse_field(weekday, 0, 7)  # 0 and 7 both mean Sunday
        
        # Convert to lists for iteration
        minute_list = [minutes] if minutes == "*" else minutes
        hour_list = [hours] if hours == "*" else hours
        day_list = [days] if days == "*" else days
        month_list = [months] if months == "*" else months
        weekday_list = [weekdays] if weekdays == "*" else weekdays
        
        # Generate all combinations
        # Note: launchd doesn't support all combinations like cron does
        # We need to be smart about how we expand these
        
        # If we have specific weekdays, create intervals for each weekday
        if weekdays != "*":
            for wd in weekday_list:
                # For each weekday, combine with time specifications
                if minutes != "*" and hours != "*":
                    # Multiple minutes and hours specified
                    for min_val in minute_list:
                        for hour_val in hour_list:
                            interval = {"Weekday": wd % 7}
                            interval["Minute"] = min_val
                            interval["Hour"] = hour_val
                            if days != "*" and len(day_list) == 1:
                                interval["Day"] = day_list[0]
                            if months != "*" and len(month_list) == 1:
                                interval["Month"] = month_list[0]
                            intervals.append(interval)
                elif minutes != "*":
                    # Multiple minutes specified
                    for min_val in minute_list:
                        interval = {"Weekday": wd % 7}
                        interval["Minute"] = min_val
                        if hours != "*" and len(hour_list) == 1:
                            interval["Hour"] = hour_list[0]
                        if days != "*" and len(day_list) == 1:
                            interval["Day"] = day_list[0]
                        if months != "*" and len(month_list) == 1:
                            interval["Month"] = month_list[0]
                        intervals.append(interval)
                elif hours != "*":
                    # Multiple hours specified
                    for hour_val in hour_list:
                        interval = {"Weekday": wd % 7}
                        interval["Hour"] = hour_val
                        if minutes != "*" and len(minute_list) == 1:
                            interval["Minute"] = minute_list[0]
                        if days != "*" and len(day_list) == 1:
                            interval["Day"] = day_list[0]
                        if months != "*" and len(month_list) == 1:
                            interval["Month"] = month_list[0]
                        intervals.append(interval)
                else:
                    # Just weekday specified
                    interval = {"Weekday": wd % 7}
                    if minutes != "*" and len(minute_list) == 1:
                        interval["Minute"] = minute_list[0]
                    if hours != "*" and len(hour_list) == 1:
                        interval["Hour"] = hour_list[0]
                    if days != "*" and len(day_list) == 1:
                        interval["Day"] = day_list[0]
                    if months != "*" and len(month_list) == 1:
                        interval["Month"] = month_list[0]
                    intervals.append(interval)
        # Multiple days specified
        elif days != "*" and len(day_list) > 1:
            for day_val in day_list:
                interval = {"Day": day_val}
                if minutes != "*" and len(minute_list) == 1:
                    interval["Minute"] = minute_list[0]
                if hours != "*" and len(hour_list) == 1:
                    interval["Hour"] = hour_list[0]
                if months != "*" and len(month_list) == 1:
                    interval["Month"] = month_list[0]
                intervals.append(interval)
        # Multiple months specified  
        elif months != "*" and len(month_list) > 1:
            for month_val in month_list:
                interval = {"Month": month_val}
                if minutes != "*" and len(minute_list) == 1:
                    interval["Minute"] = minute_list[0]
                if hours != "*" and len(hour_list) == 1:
                    interval["Hour"] = hour_list[0]
                if days != "*" and len(day_list) == 1:
                    interval["Day"] = day_list[0]
                intervals.append(interval)
        # Multiple time values - create cross products
        elif (minutes != "*" and len(minute_list) > 1) or (hours != "*" and len(hour_list) > 1):
            # Handle multiple minutes and/or hours
            actual_minutes = minute_list if minutes != "*" else ["*"]
            actual_hours = hour_list if hours != "*" else ["*"]
            
            for hour_val in actual_hours:
                for min_val in actual_minutes:
                    interval = {}
                    if min_val != "*":
                        interval["Minute"] = min_val
                    if hour_val != "*":
                        interval["Hour"] = hour_val
                    if days != "*" and len(day_list) == 1:
                        interval["Day"] = day_list[0]
                    if months != "*" and len(month_list) == 1:
                        interval["Month"] = month_list[0]
                    intervals.append(interval)
        else:
            # Simple case - single values or wildcards
            interval = {}
            if minutes != "*" and len(minute_list) == 1:
                interval["Minute"] = minute_list[0]
            if hours != "*" and len(hour_list) == 1:
                interval["Hour"] = hour_list[0]
            if days != "*" and len(day_list) == 1:
                interval["Day"] = day_list[0]
            if months != "*" and len(month_list) == 1:
                interval["Month"] = month_list[0]
            intervals.append(interval)
        
        return intervals
    
    def _parse_field(self, field: str, min_val: int, max_val: int):
        """Parse a cron field into a list of values or '*'."""
        if field == "*":
            return "*"
        
        values = []
        
        # Handle comma-separated values first (highest priority)
        if "," in field:
            for part in field.split(","):
                if "/" in part:
                    # Handle steps in parts (e.g., "1-5/2" in "1-5/2,10")
                    range_part, step = part.split("/", 1)
                    step = int(step)
                    if range_part == "*":
                        values.extend(range(min_val, max_val + 1, step))
                    elif "-" in range_part:
                        start, end = self._parse_range(range_part)
                        values.extend(range(start, end + 1, step))
                    else:
                        # Single value with step
                        val = int(range_part)
                        values.append(val)
                elif "-" in part:
                    start, end = self._parse_range(part)
                    values.extend(range(start, end + 1))
                else:
                    values.append(int(part))
        # Handle step values
        elif "/" in field:
            range_part, step = field.split("/", 1)
            step = int(step)
            if range_part == "*":
                values.extend(range(min_val, max_val + 1, step))
            else:
                # Parse the range part
                start, end = self._parse_range(range_part)
                values.extend(range(start, end + 1, step))
        # Handle ranges
        elif "-" in field:
            start, end = self._parse_range(field)
            values.extend(range(start, end + 1))
        # Single value
        else:
            values.append(int(field))
        
        return values
    
    def _parse_range(self, range_str: str) -> tuple[int, int]:
        """Parse a range string like '1-5' into start and end values."""
        parts = range_str.split("-")
        if len(parts) == 1:
            # Single value, treat as range of that value to itself
            val = int(parts[0])
            return val, val
        elif len(parts) == 2:
            return int(parts[0]), int(parts[1])
        else:
            raise ValueError(f"Invalid range format: {range_str}")
    
    def _add_calendar_dict(self, parent: ET.Element, interval: Dict[str, Any]):
        """Add a calendar interval dict."""
        dict_elem = ET.SubElement(parent, "dict")
        for key, value in interval.items():
            self._add_key_value(dict_elem, key, "integer", str(value))
    
    def _prettify_xml(self, elem: ET.Element) -> str:
        """Return a pretty-printed XML string."""
        rough_string = ET.tostring(elem, encoding='unicode')
        reparsed = minidom.parseString(rough_string)
        
        # Get the pretty XML and add proper DOCTYPE
        pretty_xml = reparsed.toprettyxml(indent="    ")
        
        # Remove the XML declaration line
        lines = pretty_xml.split('\n')
        lines = [line for line in lines if line.strip()]  # Remove empty lines
        if lines[0].startswith('<?xml'):
            lines = lines[1:]
        
        # Add proper plist DOCTYPE
        doctype = '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">'
        result = '<?xml version="1.0" encoding="UTF-8"?>\n' + doctype + '\n' + '\n'.join(lines)
        
        return result