import argparse
import re
import json

def parse_lammps_table(path):
    header_pattern = re.compile(r'^\s*Step\s+Time\s+Temp', re.I)
    data = []
    columns = None
    reading = False

    with open(path) as f:
        for line in f:
            # detect header
            if header_pattern.match(line):
                columns = line.split()
                reading = True
                continue

            # stop if table ends
            if reading and (not line.strip() or re.match(r'\D', line.strip()[0])):
                reading = False
                continue

            # parse rows
            if reading:
                parts = line.split()
                if len(parts) == len(columns):
                    row = {col: float(x) for col, x in zip(columns, parts)}
                    data.append(row)

    return data


def main():
    argparser = argparse.ArgumentParser()
    argparser.add_argument('lammps_log', type=str, help='path to the lammps log file')
    argparser.add_argument("out_file", type=str, help='path to the output file')
    args = argparser.parse_args()
    data = parse_lammps_table(args.lammps_log)
    with open(args.out_file, "w") as out_file:
        json.dump(data[0], out_file, indent=2)