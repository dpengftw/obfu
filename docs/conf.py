import os
import sys

# Add the project's src directory to sys.path so autodoc can import modules
sys.path.insert(0, os.path.abspath('../src'))

project = 'obfu'
author = 'obfu contributors'

extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.napoleon',
    'sphinx.ext.viewcode',
    'sphinx.ext.autosummary',
]

autosummary_generate = True
templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

html_theme = 'alabaster'
