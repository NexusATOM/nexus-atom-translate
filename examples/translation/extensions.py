"""Unimplemented extension examples: never registered by the offline demo.

Implement these only with real model fixtures, approved policy and target runners.
They explicitly fail rather than passing the AXPY fixture off as ECCO or ModelE.
"""


class ECCOAdapter:
    name = "ecco"
    version = "unimplemented"
    policy = "unapproved"
    source_name = "source.f90"

    async def validate(self, directory, seconds, backend):
        raise NotImplementedError(
            f"{self.name}: supply a compiled reference, approved ocean/model diagnostics, "
            "coordinate/unit alignment and representative test inputs before registration"
        )


class ModelEAdapter(ECCOAdapter):
    name = "modele"


class JuliaBackend:
    name = "julia"
    version = "unimplemented"
    output_name = "candidate.jl"
    environment = {}

    def translate(self, source):
        raise NotImplementedError("Define supported source transformations and Julia emission")

    def validation_command(self, directory):
        raise NotImplementedError(
            "Supply a Julia runner that reads model cases and writes the agreed observations schema; "
            "separate compilation from execution timings and preserve the approved numeric precision"
        )
