Program reorient

        implicit none

        integer :: i,j,k,m
        integer :: n_wat, nsteps, n_corr, n_skips, ilag, dim 
        character(len=2) :: id
        double precision :: dt
        double precision :: count
        double precision, allocatable, dimension(:,:,:) :: rOw,rH1w,rH2w
        double precision, dimension(3) :: L
        double precision :: term1, term2, term, norm1, norm2
        double precision, allocatable, dimension(:,:,:) :: e1,e2
        double precision, allocatable, dimension(:) :: c2_wat

        Character (len = 60) :: input_file
        Character (len = 60) :: config_file
        Character (len = 60) :: output_file

        ! use
        call getarg(1, input_file) ! first argument is the input file name
        call getarg(2, config_file) ! second argument is the config file name
        call getarg(3, output_file) ! third argument is the output file name

!       Read in the input file
        nsteps = 4000 
        dim = 3
        dt = .01 ! in ps (10 fs)
        n_wat = 343
        L(1) = 21.767 
        L(2) = 21.767
        L(3) = 21.767

        n_corr = nsteps - 1
        n_skips = 1

!        allocate(coord(1:nsteps,1:natom,1:dim))
        allocate(rOw(nsteps,n_wat,dim))
        allocate(rH1w(nsteps,n_wat,dim))
        allocate(rH2w(nsteps,n_wat,dim))
        allocate(e1(nsteps,n_wat,dim))
        allocate(e2(nsteps,n_wat,dim))
        allocate(c2_wat(n_corr))

!       read the trajectory file
        open(11,file=input_file,status='old')
        do i = 1, nsteps
          read(11,*)
          read(11,*)
          do j = 1, n_wat
                read(11,*) id, (rOw(i,j,k), k=1,3)
                read(11,*) id, (rH1w(i,j,k), k=1,3)
                read(11,*) id, (rH2w(i,j,k), k=1,3)
!       wrap the hydrogens to oxygen for water
                rH1w(i,j,:) = rH1w(i,j,:) - L(:)*anint((rH1w(i,j,:)-rOw(i,j,:))/L(:))
                rH2w(i,j,:) = rH2w(i,j,:) - L(:)*anint((rH2w(i,j,:)-rOw(i,j,:))/L(:))
          enddo
        enddo
        close(11)

!----------------------calculating the unit vectors---------------!

        do i = 1, nsteps
          do j = 1, n_wat

!       unit vector calculation
              e1(i,j,:) = rH1w(i,j,:) - rOw(i,j,:)
              e2(i,j,:) = rH2w(i,j,:) - rOw(i,j,:)

              norm1 = dsqrt(dot_product(e1(i,j,:),e1(i,j,:)))
              norm2 = dsqrt(dot_product(e2(i,j,:),e2(i,j,:)))

              e1(i,j,:) = e1(i,j,:)/norm1
              e2(i,j,:) = e2(i,j,:)/norm2

          enddo
        enddo

!----------------------calculation of c2---------------------------------!

        c2_wat = 0.0d0
        count = 0.0d0

        do j = 1, n_wat
          do i = 1, nsteps-n_corr, n_skips
                count = count + 2.0d0

                do k = i,i+n_corr
                    ilag = k - i
                    term1 = dot_product(e1(i,j,:),e1(k,j,:))
                    term2 = dot_product(e2(i,j,:),e2(k,j,:))
                    term = 0.5d0 * (3d0*term1**2 + 3d0*term2**2 - 2d0)
                    c2_wat(ilag+1) = c2_wat(ilag+1) + term

                enddo ! enddo for k loop
          enddo ! enddo for i loop
        enddo   ! enddo for j loop


        c2_wat = c2_wat/count
        open(21,file=output_file,status='unknown')
        do i = 1, n_corr
          write(21,'(2F18.5)') real(i-1)*dt,c2_wat(i)
        enddo

        End Program reorient
