Small instrument files to try the readers on. Measured, not simulated.

`handheld_xrf_304.csv` and `handheld_xrf_4140.csv`: the first four readings of a steel sold as X5CrNi18-10 (304) and one sold as 42CrMo4 (4140), from a handheld XRF. Cut by us from the tables of Seidel et al. 2021, [Rodare record 958](https://rodare.hzdr.de/record/958), CC BY 4.0; columns without element data were left out.

`python -m ident.assay data/examples/handheld_xrf_304.csv --instrument "handheld XRF"`
