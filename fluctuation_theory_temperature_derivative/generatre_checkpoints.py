from fluctuation_theory_temperature_derivative.CheckpointGenerator import NVTSimpleSystem
import argparse
def main():
    argparser = argparse.ArgumentParser()
    argparser.add_argument('config', type=str, help='path to the config file')
    args = argparser.parse_args()
    config_file = args.config
    system = NVTSimpleSystem(config_file)
    system.submit_job()