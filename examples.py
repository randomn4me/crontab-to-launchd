#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

from crontab_to_launchd.parser import CrontabParser
from crontab_to_launchd.generator import LaunchdGenerator

examples = [
    # Minute-based schedules
    ("* * * * *", "Every minute", "/usr/bin/every_minute.sh"),
    ("*/5 * * * *", "Every 5 minutes", "/usr/bin/five_minutes.sh"),
    ("*/10 * * * *", "Every 10 minutes", "/usr/bin/ten_minutes.sh"),
    ("*/15 * * * *", "Every 15 minutes", "/usr/bin/quarter_hour.sh"),
    ("*/30 * * * *", "Every 30 minutes", "/usr/bin/half_hour.sh"),
    
    # Hour-based schedules
    ("0 * * * *", "Every hour", "/usr/bin/hourly.sh"),
    ("0 */2 * * *", "Every 2 hours", "/usr/bin/two_hours.sh"),
    ("0 */3 * * *", "Every 3 hours", "/usr/bin/three_hours.sh"),
    ("0 */4 * * *", "Every 4 hours", "/usr/bin/four_hours.sh"),
    ("0 */6 * * *", "Every 6 hours", "/usr/bin/six_hours.sh"),
    ("0 */12 * * *", "Every 12 hours", "/usr/bin/twelve_hours.sh"),
    
    # Daily schedules
    ("0 0 * * *", "Every day at midnight", "/usr/bin/midnight.sh"),
    ("0 1 * * *", "Every day at 1am", "/usr/bin/one_am.sh"),
    ("0 2 * * *", "Every day at 2am", "/usr/bin/two_am.sh"),
    ("0 8 * * *", "Every day at 8am", "/usr/bin/eight_am.sh"),
    ("30 14 * * *", "Every day at 2:30pm", "/usr/bin/two_thirty_pm.sh"),
    
    # Weekly schedules
    ("0 0 * * 0", "Every Sunday at midnight", "/usr/bin/sunday.sh"),
    ("0 0 * * 1-5", "Every weekday at midnight", "/usr/bin/weekdays.sh"),
    ("0 0 * * 6,0", "Every weekend at midnight", "/usr/bin/weekend.sh"),
    ("0 9 * * 1", "Every Monday at 9am", "/usr/bin/monday_morning.sh"),
    
    # Monthly schedules
    ("0 0 1 * *", "First day of every month", "/usr/bin/monthly.sh"),
    ("0 0 15 * *", "15th of every month", "/usr/bin/mid_month.sh"),
    ("0 0 1 */2 *", "Every other month", "/usr/bin/bimonthly.sh"),
    ("0 0 1 */3 *", "Every quarter", "/usr/bin/quarterly.sh"),
    ("0 0 1 */6 *", "Every 6 months", "/usr/bin/semiannual.sh"),
    
    # Yearly schedules
    ("0 0 1 1 *", "Every year on January 1st", "/usr/bin/new_year.sh"),
    ("0 0 14 2 *", "Every Valentine's Day", "/usr/bin/valentine.sh"),
    ("0 0 25 12 *", "Every Christmas", "/usr/bin/christmas.sh"),
    
    # Complex schedules
    ("15,45 * * * *", "At 15 and 45 minutes past the hour", "/usr/bin/twice_hourly.sh"),
    ("0 9-17 * * 1-5", "Every hour from 9am to 5pm on weekdays", "/usr/bin/business_hours.sh"),
    ("0 0 * * 1-5", "Weekdays at midnight", "/usr/bin/weeknight.sh"),
    ("*/20 9-17 * * 1-5", "Every 20 minutes during business hours", "/usr/bin/workday_check.sh"),
    
    # Special strings
    ("@reboot", "At system startup", "/usr/bin/startup.sh"),
    ("@daily", "Once a day at midnight", "/usr/bin/daily.sh"),
    ("@hourly", "Once an hour at the beginning of the hour", "/usr/bin/hourly_special.sh"),
    ("@weekly", "Once a week at midnight on Sunday", "/usr/bin/weekly.sh"),
    ("@monthly", "Once a month at midnight on the 1st", "/usr/bin/monthly_special.sh"),
    ("@yearly", "Once a year at midnight on January 1st", "/usr/bin/yearly.sh"),
]

def main():
    parser = CrontabParser()
    generator = LaunchdGenerator()
    
    print("Crontab to Launchd Conversion Examples")
    print("=" * 80)
    
    for i, (cron_expr, description, command) in enumerate(examples, 1):
        print(f"\n{i}. {description}")
        print(f"   Crontab: {cron_expr} {command}")
        
        # Create full crontab line
        if cron_expr.startswith("@"):
            crontab_line = f"{cron_expr} {command}"
        else:
            crontab_line = f"{cron_expr} {command}"
        
        try:
            # Parse the crontab
            entry = parser.parse(crontab_line)
            
            # Generate launchd XML
            label = f"com.example.job{i}"
            xml_output = generator.generate(entry, label)
            
            # Show key scheduling elements from the XML
            import re
            if "StartInterval" in xml_output:
                interval = re.search(r'<key>StartInterval</key>\s*<integer>(\d+)</integer>', xml_output, re.DOTALL)
                if interval:
                    seconds = int(interval.group(1))
                    if seconds < 60:
                        print(f"   Launchd: StartInterval = {seconds} seconds")
                    elif seconds < 3600:
                        print(f"   Launchd: StartInterval = {seconds} seconds ({seconds//60} minutes)")
                    else:
                        print(f"   Launchd: StartInterval = {seconds} seconds ({seconds//3600} hours)")
            elif "RunAtLoad" in xml_output and "<true" in xml_output:
                print(f"   Launchd: RunAtLoad = true")
            elif "StartCalendarInterval" in xml_output:
                print(f"   Launchd: StartCalendarInterval")
                # Check if it's an array of intervals by finding the StartCalendarInterval key
                start_idx = xml_output.find("<key>StartCalendarInterval</key>")
                if start_idx > 0:
                    # Check what follows the key
                    after_key = xml_output[start_idx + len("<key>StartCalendarInterval</key>"):].strip()
                    if after_key.startswith("<array>"):
                        # Multiple intervals
                        intervals = re.findall(r'<dict>(.*?)</dict>', xml_output.replace('\n', ' '), re.DOTALL)
                        for idx, interval_text in enumerate(intervals[:5]):  # Show first 5
                            fields = []
                            for field in ["Minute", "Hour", "Day", "Month", "Weekday"]:
                                match = re.search(f'<key>{field}</key>\s*<integer>(\d+)</integer>', interval_text)
                                if match:
                                    fields.append(f"{field}={match.group(1)}")
                            if fields:
                                print(f"           [{idx+1}] {', '.join(fields)}")
                        if len(intervals) > 5:
                            print(f"           ... and {len(intervals)-5} more intervals")
                    else:
                        # Single interval
                        fields = []
                        for field in ["Minute", "Hour", "Day", "Month", "Weekday"]:
                            match = re.search(f'<key>{field}</key>\s*<integer>(\d+)</integer>', xml_output)
                            if match:
                                fields.append(f"{field}={match.group(1)}")
                        if fields:
                            print(f"           {', '.join(fields)}")
                        
        except Exception as e:
            print(f"   Error: {e}")
    
    print("\n" + "=" * 80)
    print("To convert any of these examples, use:")
    print('nix run . -- "CRONTAB_EXPR COMMAND" com.example.label')
    print("\nExample:")
    print('nix run . -- "*/5 * * * * /usr/bin/check.sh" com.example.check')

if __name__ == "__main__":
    main()