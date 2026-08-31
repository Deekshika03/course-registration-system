def get_course_icon(course_code):
    """Return Font Awesome icon class based on course code"""
    icons = {
        'CS': 'fas fa-laptop-code',
        'MATH': 'fas fa-calculator',
        'ENG': 'fas fa-book-open',
        'PHYS': 'fas fa-atom',
        'CHEM': 'fas fa-flask',
        'BUS': 'fas fa-briefcase',
        'ECON': 'fas fa-chart-line',
        'ART': 'fas fa-palette',
        'MUS': 'fas fa-music',
        'HIST': 'fas fa-landmark',
        'BIO': 'fas fa-dna',
        'PSYC': 'fas fa-brain'
    }
    
    # Extract subject prefix from course code
    prefix = ''.join([c for c in course_code if c.isalpha()])
    return icons.get(prefix, 'fas fa-graduation-cap')