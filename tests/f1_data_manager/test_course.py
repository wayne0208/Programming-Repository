import pytest

from datamodel import Course, load_seed_data
from f1_data_manager.course_manager import add_course

seed_data, warnings = load_seed_data()

def test_add_course_success():
    pass
