${headers}
echo Time is `date`
echo Directory is `pwd`

module purge
source activate base
conda activate fluc_theory_lammps

python -c '${python_code}'

echo Ending Time is `date`
exit 0
