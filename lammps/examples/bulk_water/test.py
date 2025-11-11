from string import Template
template = open("/home/i007s230/work/git_repos/fluct-theory-code/lammps/fluctuation_theory_lammps/slurm_script_templates/nvt_template.sh").read()
template = Template(template)
substitutions = {
      "headers": "headers",
      "job_name": "",
      "config_file": "",
      "lammps_file": ""}
slurm_script = template.substitute(substitutions)

print(slurm_script)