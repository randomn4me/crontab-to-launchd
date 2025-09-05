import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class CrontabEntry:
    minute: Optional[str] = None
    hour: Optional[str] = None
    day: Optional[str] = None
    month: Optional[str] = None
    weekday: Optional[str] = None
    command: Optional[str] = None
    special: Optional[str] = None


class CrontabParser:
    SPECIAL_STRINGS = {
        "@yearly": "0 0 1 1 *",
        "@annually": "0 0 1 1 *",
        "@monthly": "0 0 1 * *",
        "@weekly": "0 0 * * 0",
        "@daily": "0 0 * * *",
        "@midnight": "0 0 * * *",
        "@hourly": "0 * * * *",
        "@reboot": None,  # Special case
    }
    
    def parse(self, crontab_line: str) -> CrontabEntry:
        if not crontab_line or not crontab_line.strip():
            raise ValueError("Empty crontab line")
        
        line = crontab_line.strip()
        
        # Check for special strings
        if line.startswith("@"):
            parts = line.split(None, 1)
            if len(parts) != 2:
                raise ValueError(f"Invalid special crontab format: {line}")
            
            special = parts[0]
            command = parts[1]
            
            if special not in self.SPECIAL_STRINGS:
                raise ValueError(f"Unknown special string: {special}")
            
            if special == "@reboot":
                return CrontabEntry(special=special, command=command)
            
            # Convert special string to normal cron format but preserve special field
            expanded = self.SPECIAL_STRINGS[special]
            entry = self.parse(f"{expanded} {command}")
            entry.special = special  # Preserve the special string
            return entry
        
        # Parse regular crontab format
        # Split into at least 6 parts (5 time fields + command)
        parts = line.split(None, 5)
        
        if len(parts) < 6:
            raise ValueError(f"Invalid crontab format (need at least 6 fields): {line}")
        
        return CrontabEntry(
            minute=parts[0],
            hour=parts[1],
            day=parts[2],
            month=parts[3],
            weekday=parts[4],
            command=parts[5]
        )
    
    def validate_field(self, field: str, min_val: int, max_val: int) -> bool:
        """Validate a crontab time field."""
        if field == "*":
            return True
        
        # Handle step values (*/5, 1-5/2)
        if "/" in field:
            range_part, step = field.split("/", 1)
            if not step.isdigit() or int(step) == 0:
                return False
            if range_part == "*":
                return True
            field = range_part
        
        # Handle ranges (1-5)
        if "-" in field:
            parts = field.split("-")
            if len(parts) != 2:
                return False
            try:
                start, end = int(parts[0]), int(parts[1])
                return min_val <= start <= max_val and min_val <= end <= max_val and start <= end
            except ValueError:
                return False
        
        # Handle comma-separated values (1,3,5)
        if "," in field:
            for part in field.split(","):
                if not self.validate_field(part, min_val, max_val):
                    return False
            return True
        
        # Handle single values
        try:
            val = int(field)
            return min_val <= val <= max_val
        except ValueError:
            return False
