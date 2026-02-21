from datetime import datetime
from zoneinfo import ZoneInfo

NEW_YORK_TZ = ZoneInfo('America/New_York')


def print_msg(msg):
    dt = datetime.now().astimezone(NEW_YORK_TZ).strftime('%Y-%m-%d %I:%M:%S %p')
    print(f'{dt} - {msg}')


def get_diff(new_dict, old_dict={}):
    diff = {}
    for k, v in new_dict.items():
        old_v = old_dict.get(k)
        if old_v != v:
            diff[k] = f'{old_v} -> {v}'
    return diff
