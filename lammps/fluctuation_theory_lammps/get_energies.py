import re
import yaml
import argparse

def main():
    argparser = argparse.ArgumentParser()
    argparser.add_argument('lammps_log', type=str, help='path to the lammps log file')
    argparser.add_argument("out_file", type=str, help='path to the output file')
    args = argparser.parse_args()
    # Define the regex pattern
    pattern = re.compile(r'^(keywords:|data:$|---$|\.\.\.$|  - \[)')
    yaml_text = []
    # Open the input file and the output file
    with open(args.lammps_log, 'r') as input_file:
        # Iterate through each line in the input file
        for line in input_file:
            # Check if the line matches the regex pattern
            if pattern.match(line):
                # Write the matching line to the output file
                yaml_text.append(line)

    yaml_test = "".join(yaml_text)

    yaml_dict = yaml.safe_load(yaml_test)

    pe_index = yaml_dict["keywords"].index("PotEng")
    ke_index = yaml_dict["keywords"].index("KinEng")

    pe = yaml_dict["data"][0][pe_index]
    ke = yaml_dict["data"][0][ke_index]

    with open(args.out_file, "w") as f:
        f.write(str(pe + ke))