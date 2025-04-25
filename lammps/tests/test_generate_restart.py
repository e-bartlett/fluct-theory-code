import os
import shutil
from importlib import resources
import tests as tests_package
from  fluctuation_theory_lammps.generate_checkpoints import RestartGenerator
def load_asset(filename: str) -> str:
    return resources.files(tests_package).joinpath("assets", filename)
def test_generate_restart(tmp_path):
    os.chdir(tmp_path)
    shutil.copy(load_asset("config.json"), tmp_path)
    shutil.copy(load_asset("in.nvt"), tmp_path)
    shutil.copy(load_asset("data.water"), tmp_path)
    restart_generator = RestartGenerator("in.nvt", "config.json")
    restart_generator.generate_slurm_script()
    with open(load_asset("Bulk_Water_Example_nvt.sh")) as expected_file, open(os.path.join(tmp_path, "Bulk_Water_Example_nvt.sh")) as actual_file:
        assert expected_file.readlines() == actual_file.readlines()
    
