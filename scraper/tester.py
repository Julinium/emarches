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

    refex = True    # Refresh existing
    impli = False   # Import links
    nodce = False   # Skip DCE
    getre = True    # Get results
    ddllk = 30      # Deadline for Tenders links
    bdclk = 30      # Deadline for BDCs links
    ddlrs = 60      # Deadline for Tenders results
    bdcrs = 30      # Deadline for BDCs results

    from worker import linkify, dceify, bdcify, tenderify, resultify
    # dceify()
    # tenderify(linkify(impli, refex, ddllk), refex, nodce, getre)
    # bdcify(bdclk)
    # resultify(ddlrs)

    # from bonner import save_results
    save_results(bdcrs)

    pass


if __name__ == '__main__':
    main()

