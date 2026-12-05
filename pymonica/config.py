"""Compatibility exports for the local M.O.N.I.C.A. chat configuration.

The chat configuration lives under pymonica.monica.config in this edition;
older startup code imports it from pymonica.config.
"""
from .monica.config import MonicaConfig, get_config, load_config

__all__ = ["MonicaConfig", "get_config", "load_config"]
