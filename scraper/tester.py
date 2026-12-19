import os
import sys
# import traceback

import django

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(project_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'emarches.settings')
django.setup()

def main():
    
    # from nas.duu import ddp
    # ddp()

    # from nas.duu import purify
    # purify(10, False)

    from worker import linkify, dceify, bdcify, tenderify, resultify
    # linkify()
    # tenderify(linkify(False, False, 15), False, False, True)
    # dceify()
    # bdcify(30)
    resultify(90)


    # from bonner import save_results
    # save_results(30)

    pass


if __name__ == '__main__':
    main()

