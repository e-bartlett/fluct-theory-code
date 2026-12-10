#!/usr/bin/env python3
"""
Inverse-temperature derivative dg(r)/dbeta from an ordinary LAMMPS trajectory.

Need two files from any run:

  1. a dump with the atom types and positions     (dump ... custom ... id type x y z)
  2. the energy at the same timesteps             (two columns: step  energy)

The fluctuation estimator (Piskulich & Thompson, J. Chem. Phys. 152, 011102 (2020)):

    dg(r)/dbeta = <g(r)><E> - <g(r) E>      (beta = 1/kB T)

dg/dbeta is in the energy units of E (e.g. kcal/mol for units real).

Example:
    python rdf_dbeta_posthoc.py traj.lammpstrj energy.txt --types 1 1

Writes rdf_dbeta.txt with columns:  r  g  dg/dbeta  dg/dbeta_err
Only needs numpy (matplotlib optional, for --plot).
"""

import argparse
import numpy as np

# ----------------------------------------------------------------------------
# Reading files
# ----------------------------------------------------------------------------

def read_dump(path):
    """Yield (timestep, box_lengths, types, positions) for each frame of a LAMMPS dump.

    Needs an orthogonal box and the columns  type x y z  (any order, others ignored).
    """
    with open(path) as f:
        while True:
            line = f.readline()
            if not line:
                return                                  # end of file
            if not line.startswith("ITEM: TIMESTEP"):
                continue
            step = int(f.readline())
            f.readline()                                # ITEM: NUMBER OF ATOMS
            natoms = int(f.readline())
            f.readline()                                # ITEM: BOX BOUNDS ...
            box = np.array([f.readline().split()[:2] for _ in range(3)], dtype=float)
            L = box[:, 1] - box[:, 0]
            columns = f.readline().split()[2:]          # ITEM: ATOMS id type x y z ...
            data = np.array([f.readline().split() for _ in range(natoms)], dtype=float)
            types = data[:, columns.index("type")].astype(int)
            xyz = data[:, [columns.index(c) for c in ("x", "y", "z")]]
            yield step, L, types, xyz


def read_energy(path):
    """Return {timestep: energy} from a two-column text file (lines starting with # ignored)."""
    data = np.loadtxt(path, comments="#", usecols=(0, 1), ndmin=2)
    return {int(step): e for step, e in data}


# ----------------------------------------------------------------------------
# g(r) for one frame
# ----------------------------------------------------------------------------

def rdf_one_frame(xyz_a, xyz_b, L, edges, same_type):
    """g(r) for one frame, using the minimum-image convention."""
    d = xyz_a[:, None, :] - xyz_b[None, :, :]          # every a-b displacement
    d -= L * np.round(d / L)                            # minimum image
    r = np.sqrt((d ** 2).sum(axis=2))

    na, nb = len(xyz_a), len(xyz_b)
    if same_type:
        r = r[np.triu_indices(na, k=1)]                 # each pair once, no self
        npairs = na * (na - 1) / 2
    else:
        r = r.ravel()
        npairs = na * nb

    counts, _ = np.histogram(r, bins=edges)
    shell_vol = 4.0 / 3.0 * np.pi * (edges[1:] ** 3 - edges[:-1] ** 3)
    ideal = npairs * shell_vol / np.prod(L)             # pairs expected in an ideal gas
    return counts / ideal


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

def main():
    p = argparse.ArgumentParser(description="dg(r)/dbeta from a LAMMPS dump + energy file.")
    p.add_argument("dump", help="LAMMPS dump file (custom: id type x y z)")
    p.add_argument("energy", help="text file: timestep energy")
    p.add_argument("--types", nargs=2, type=int, default=[1, 1], metavar=("A", "B"),
                   help="atom types of the pair (default: 1 1)")
    p.add_argument("--rmax", type=float, default=None, help="max r (default: half the box)")
    p.add_argument("--nbins", type=int, default=200, help="number of bins (default 200)")
    p.add_argument("--nblocks", type=int, default=5, help="blocks for error bars (default 5)")
    p.add_argument("--skip", type=int, default=0, help="skip frames before this timestep")
    p.add_argument("-o", "--out", default="rdf_dbeta.txt", help="output file")
    p.add_argument("--plot", default=None, help="also save a plot, e.g. rdf_dbeta.png")
    args = p.parse_args()

    energy = read_energy(args.energy)
    type_a, type_b = args.types
    same = type_a == type_b

    # --- loop over frames: one g(r) and one E per frame ---
    g_frames, e_frames = [], []
    edges = None
    for step, L, types, xyz in read_dump(args.dump):
        if step < args.skip:
            continue
        if step not in energy:
            print(f"  warning: no energy for step {step}, frame skipped")
            continue
        if edges is None:
            rmax = args.rmax if args.rmax else L.min() / 2
            edges = np.linspace(0.0, rmax, args.nbins + 1)
        g_frames.append(rdf_one_frame(xyz[types == type_a], xyz[types == type_b],
                                      L, edges, same))
        e_frames.append(energy[step])
        if len(g_frames) % 500 == 0:
            print(f"  {len(g_frames)} frames read")

    g = np.array(g_frames)            # shape (nframes, nbins)
    E = np.array(e_frames)            # shape (nframes,)
    n = len(E)
    if n < 2 * args.nblocks:
        raise SystemExit(f"only {n} matching frames -- need more (check the energy file steps)")
    print(f"{n} frames used")

    # --- the estimator: dg/dbeta = <g><E> - <gE> = minus the covariance of g with E ---
    def dg_dbeta_of(gg, ee):
        return -((gg - gg.mean(axis=0)) * (ee - ee.mean())[:, None]).mean(axis=0)

    g_avg = g.mean(axis=0)
    dgdb = dg_dbeta_of(g, E)

    # --- error bars: split the run into blocks, standard error over blocks ---
    blocks = np.array_split(np.arange(n), args.nblocks)
    dgdb_blocks = np.array([dg_dbeta_of(g[b], E[b]) for b in blocks])
    dgdb_err = dgdb_blocks.std(axis=0, ddof=1) / np.sqrt(args.nblocks)

    r = 0.5 * (edges[1:] + edges[:-1])
    np.savetxt(args.out, np.column_stack([r, g_avg, dgdb, dgdb_err]),
               fmt="%.10g",
               header=f"types {type_a} {type_b}, {n} frames, {args.nblocks} blocks\n"
                      "r  g(r)  dg/dbeta  dg/dbeta_err")
    print(f"wrote {args.out}")

    if args.plot:
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(6, 6))
        ax1.plot(r, g_avg)
        ax1.set_ylabel("g(r)")
        ax2.fill_between(r, dgdb - dgdb_err, dgdb + dgdb_err, alpha=0.3)
        ax2.plot(r, dgdb)
        ax2.axhline(0, color="gray", lw=0.5)
        ax2.set_ylabel("dg/dβ  (energy units)")
        ax2.set_xlabel("r")
        fig.tight_layout()
        fig.savefig(args.plot, dpi=150)
        print(f"wrote {args.plot}")


if __name__ == "__main__":
    main()
