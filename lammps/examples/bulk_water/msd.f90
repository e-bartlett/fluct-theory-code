PROGRAM MSD_Calculation
  IMPLICIT NONE
    integer :: num_atoms
    integer :: time_step
    integer :: time_step_0
    integer :: time_step_i
    integer :: i
    integer :: j
    real :: x, y, z
    Character(len = 7) :: atoms
    Character(len = 12) :: timestep_str
    integer :: atom_index
    real, allocatable :: coords_0(:, :)
    real, allocatable :: coords_i(:, :)
    real, allocatable :: square_displacement(:)
    integer stat
    real :: running_sum_displacement
    Character (len = 60) :: input_file
    Character (len = 60) :: config_file
    Character (len = 60) :: output_file

    ! use 
    call getarg(1, input_file) ! first argument is the input file name
    call getarg(2, config_file) ! second argument is the config file name
    call getarg(3, output_file) ! third argument is the output file name

    open(unit=1, file=input_file)
    open(unit=2, file=output_file, status='replace')
    read(1,*) num_atoms
    read(1,*) atoms, timestep_str, time_step_0
    allocate(coords_0(num_atoms, 3))
    allocate(coords_i(num_atoms, 3))
    allocate(square_displacement(num_atoms))
    DO i = 1, num_atoms
      READ(1, *) atom_index, x, y, z
      coords_0(i, 1) = x
      coords_0(i, 2) = y
      coords_0(i, 3) = z
    END DO
    close(1)
    open(unit=1, file=input_file)
    DO WHILE (.TRUE.)
      read(1,*, iostat=stat)
      if (stat /= 0) EXIT
      read(1,*, iostat=stat) atoms, timestep_str, time_step_i
      DO i = 1, num_atoms
        READ(1, *) atom_index, x, y, z
        coords_i(i, 1) = x
        coords_i(i, 2) = y
        coords_i(i, 3) = z
      END DO
      running_sum_displacement = 0
      DO i = 1, 3
        DO j = 1, num_atoms
          running_sum_displacement = running_sum_displacement + (coords_i(j, i) - coords_0(j, i))**2
        END DO
      END DO
      ! msd should be written with a \n between each time step and space between time step and msd
      write(2, "(g0)", advance='no') (time_step_i - time_step_0) 
      write(2, "(g0)", advance='no') " "
      write(2, "(g0)") (running_sum_displacement / num_atoms)
    END DO
    close(2)
    close(1)
END PROGRAM