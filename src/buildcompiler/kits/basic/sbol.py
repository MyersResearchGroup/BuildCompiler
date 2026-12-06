"""BASIC SEVA SBOL bindings and archived catalog."""

from collections.abc import Mapping
from importlib.resources import files
from types import MappingProxyType
from typing import Final

import sbol3

from ...sbol.records import Binding, DomainObject, catalog_bindings
from .. import KitPreset, load_catalog_resource
from . import plasmids

_NAMESPACE = "https://github.com/MyersResearchGroup/BuildCompiler/kits/basic"

_VERSION_URI = f"{_NAMESPACE}/1"

CATALOG_COLLECTION: Final = f"{_VERSION_URI}/basic_seva"

SBOL_PRESET: Final = KitPreset(
    "https://github.com/MyersResearchGroup/BuildCompiler/kits/basic/basic_seva",
    (CATALOG_COLLECTION,),
    "https://doi.org/10.1093/synbio/ysac023",
)

SBOL_BINDINGS: Final[Mapping[DomainObject, Binding]] = MappingProxyType(
    {
        **catalog_bindings(
            _NAMESPACE,
            _VERSION_URI,
            (
                (plasmids.BASIC_SEVA_15a_10, "addgene_178913", ()),
                (plasmids.BASIC_SEVA_16_10, "addgene_178914", ()),
                (plasmids.BASIC_SEVA_17_10, "addgene_178915", ()),
                (plasmids.BASIC_SEVA_17_pKD46_10, "addgene_178917", ()),
                (plasmids.BASIC_SEVA_19_10, "addgene_178916", ()),
                (plasmids.BASIC_SEVA_25a_10, "addgene_178918", ()),
                (plasmids.BASIC_SEVA_26_10, "addgene_178919", ()),
                (plasmids.BASIC_SEVA_27_10, "addgene_178920", ()),
                (plasmids.BASIC_SEVA_27_pKD46_10, "addgene_178922", ()),
                (plasmids.BASIC_SEVA_29_10, "addgene_178921", ()),
                (plasmids.BASIC_SEVA_35a_10, "addgene_178923", ()),
                (plasmids.BASIC_SEVA_36_10, "addgene_178924", ()),
                (plasmids.BASIC_SEVA_37_10, "addgene_178925", ()),
                (plasmids.BASIC_SEVA_37_pKD46_10, "addgene_178927", ()),
                (plasmids.BASIC_SEVA_39_10, "addgene_178926", ()),
                (plasmids.BASIC_SEVA_45a_10, "addgene_178928", ()),
                (plasmids.BASIC_SEVA_46_10, "addgene_178929", ()),
                (plasmids.BASIC_SEVA_47_10, "addgene_178930", ()),
                (plasmids.BASIC_SEVA_47_pKD46_10, "addgene_178932", ()),
                (plasmids.BASIC_SEVA_49_10, "addgene_178931", ()),
                (plasmids.BASIC_SEVA_5a5a_10, "addgene_178933", ()),
                (plasmids.BASIC_SEVA_5a6_10, "addgene_178934", ()),
                (plasmids.BASIC_SEVA_5a7_10, "addgene_178935", ()),
                (plasmids.BASIC_SEVA_5a7_pKD46_10, "addgene_178937", ()),
                (plasmids.BASIC_SEVA_5a9_10, "addgene_178936", ()),
                (plasmids.BASIC_SEVA_65a_10, "addgene_178938", ()),
                (plasmids.BASIC_SEVA_66_11, "addgene_194213", ()),
                (plasmids.BASIC_SEVA_67_10, "addgene_178940", ()),
                (plasmids.BASIC_SEVA_67_pKD46_10, "addgene_178942", ()),
                (plasmids.BASIC_SEVA_69_11, "addgene_194214", ()),
            ),
        ),
    }
)


def load_catalog() -> sbol3.Document:
    return load_catalog_resource(
        files(__package__ or __name__).joinpath("basic_seva.ttl")
    )
