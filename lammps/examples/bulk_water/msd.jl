using Chemfiles
using JSON3
using Statistics

function find_average_msd_for_timestep(t0, t_current)
  square_displacement = sum((t0 - t_current) .^ 2, dims = 1)
  return mean(square_displacement)[1,1]
end

function write_msds_to_file(file, dump_freq, output_file)
  t0 = read_step(file, 0)
  t_current = read_step(file, 0)
  open(output_file, "w") do f
    for i in 0:(length(file) - 2)
      t_current = read_step(file, i)
      avg_msd = find_average_msd_for_timestep(positions(t0), positions(t_current))
      time_step = i * dump_freq
      println(f, time_step, ",", avg_msd)
    end
  end
end


function main(input_file, config_file, output_file)
  file = Trajectory(input_file)
  paramaters = JSON3.read(read(config_file, String), Dict)
  dump_freq = paramaters["dump_frequency"]
  write_msds_to_file(file, dump_freq, output_file)
end

main(ARGS[1], ARGS[2], ARGS[3])