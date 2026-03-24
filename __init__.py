'''
Case_load_cuha Package
==========================================

A package for analyzing case load data from CUHA.

Modules:
    data:
        files
        output   
    logs: Log management and analysis
    src: Core analysis modules
        utils: Utility functions and helpers
            config: Configuration settings

   
'''

__version__ = "1.1.1"
__author__ = "Luis Campoy"

# Make core modules available at package level
from . import src
from . import utils

__all__ = ['src', 'utils']