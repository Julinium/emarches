import os, sys, traceback, django, argparse
# from datetime import datetime
from datetime import timedelta
from django.utils import timezone

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(project_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'emarches.settings')
django.setup()

from base.models import Tender, Link, Machine, Parkour, Harvest
from scraper import bonner
from scraper import constants as C
from scraper import downer, getter, helper, linker, merger


def linkify(import_links=False, refresh_existing=False, ddl_days=10):
    unhandled_links = list(
        Link.objects.filter(tender__isnull=True).order_by("-created") | Link.objects.filter(handled=False).order_by("-created")
        )
    helper.printMessage('INFO', 'w.linkify', f"Found { len(unhandled_links) } unhandled links.")

    unhandled_chronos = [l.chrono for l in unhandled_links]

    if not import_links:
        back_days = ddl_days
        links_crawled = linker.getLinks(back_days)
        helper.printMessage('INFO', 'w.linkify', f"Crawled { len(links_crawled) } live links.")
        merged_links_crawled = linker.mergeLinks(links_crawled)
        unique_crawled_links = [l for l in merged_links_crawled if l.chrono not in unhandled_chronos]
        # unhandled_links += merged_links_crawled
        if refresh_existing == False:
            new_crawled_links = list(
                Link.objects.filter(chrono__in=unique_crawled_links, tender__isnull=True).order_by("-created")
            )
            helper.printMessage('DEBUG', 'w.linkify', f"{ len(new_crawled_links) }/{ len(unique_crawled_links) } crawled links are new.")
        unhandled_links += unique_crawled_links

    if refresh_existing:
        links_saved = linker.db2Links(ddl_days) # if refresh_existing else []
        helper.printMessage('INFO', 'w.linkify', f"Found { len(links_saved) } saved links.")
        if links_saved != []:
            # unhandled_chronos = [l.chrono for l in unhandled_links]
            unique_saved_links = [l for l in links_saved if l.get("chrono") not in unhandled_chronos]

            helper.printMessage('INFO', 'w.linkify', f"Merging { len(unique_saved_links) } unique saved links ...")
            merged_links_saved = linker.mergeLinks(unique_saved_links)
            unhandled_links += merged_links_saved

    helper.printMessage('DEBUG', 'w.linkify', f"Count of links to handle: {len(unhandled_links)} ...", 1)

    return unhandled_links

def tenderify(links=[], refresh_existing=False, skip_dce=False, get_results=True):
    started = timezone.now()
    saving_errors = False
    tenders_created, tenders_updated = 0 , 0

    links_length = len(links)
    if links_length > 0:
        i = 0
        handled = 0
        helper.printMessage('INFO', 'w.tenderify', f"▶▶▶ Getting Data for {links_length} links ... ", 2, 0)
        for l in links:
            i += 1
            helper.printMessage('INFO', 'w.tenderify', f"▷▷ Getting Data for link {i:03}/{links_length:03}", 1)
            jsono = getter.getJson(l, not refresh_existing)            
            if jsono:
                handled += 1
                tender, creation_mode, changes_found = merger.saveTender(jsono, l, skip_dce, get_results)
                if creation_mode == True:
                    tenders_created += 1
                    helper.printMessage('INFO', 'w.tenderify', f"◁◁ Created Tender {tender.chrono}")
                else:
                    if changes_found == True:
                        tenders_updated += 1
                        helper.printMessage('INFO', 'w.tenderify', f"◁◁ Tender {tender.chrono} updated.")

            if handled > 0:
                if handled % C.BURST_LENGTH == 0:
                    helper.printMessage('DEBUG', 'w.tenderify', f"Burst { C.BURST_LENGTH } hit at {i:03}. Handled { tenders_created + tenders_updated } = { tenders_created }C + {tenders_updated }U.", 1)
                    helper.sleepRandom(C.SLEEP_BUR_MIN, C.SLEEP_BUR_MAX, f"Backing off after a burst")
                    handled = 0
    else:
        saving_errors = True
        helper.printMessage('ERROR', 'w.tenderify', "◆◆◆◆◆◆◆◆◆◆ Links list was empty ◆◆◆◆◆◆◆◆◆◆", 2)

    try:
        machine_info = helper.get_system_info()
        machine, created = Machine.objects.get_or_create(
            hostname=machine_info['hostname'],
            os_family=machine_info['os_family'],
            processor=machine_info['processor'],
            defaults={
                "ip_address": machine_info['ip_address'],
                "os_version": machine_info['os_version'],
                "os_release": machine_info['os_release'],
                "architecture": machine_info['architecture'],
                "python_version": machine_info['python_version'],
            }
        )
        if created:
            helper.printMessage('INFO', 'l.getLinks', f'Created Machine info: {machine_info['hostname']}')
        else:
            helper.printMessage('INFO', 'l.getLinks', f'Machine info already exists: {machine_info['hostname']}', 1)

        harvest = Harvest.objects.create(
                started         = started,
                finished        = timezone.now(),
                machine         = machine,
                links_handled   = links_length,
                tenders_created = tenders_created,
                tenders_updated = tenders_updated,
                successfull = not saving_errors,
            )

        if harvest:
            helper.printMessage('DEBUG', 'l.getLinks', 'Created Harvest record.')
        else:
            helper.printMessage('ERROR', 'l.getLinks', 'Errors occurred while creating Harvest record.')

    except Exception as e:
        helper.printMessage('ERROR', 'l.getLinks', f'Error while handling Machine info: {str(e)}', 2,2)
    
    return tenders_created, tenders_updated, saving_errors

def bdcify(pub_days=10, refresh_existing=False, get_results=True):
    helper.printMessage('===', 'w.bdcify', f"▶▶▶▶▶ Started Purchase orders ◀◀◀◀◀", 3, 1)
    bonner.save_bdcs(pub_days, refresh_existing)
    if get_results is True : bonner.save_results(pub_days)

def dceify():
    i = 0
    files_downloaded, files_failed = 0, 0
    try:
        helper.printMessage('INFO', 'w.dceify', "▶▶▶ Getting the list of DCE files to download ...", 1)
        dceables = downer.getFileables()
        c = dceables.count()
        helper.printMessage('INFO', 'w.dceify', f"▶▶▶ Started getting DCE files for { c } items ...", 1)
        for d in dceables:
            i += 1
            helper.printMessage('INFO', 'w.dceify', f"▶▶ Getting DCE files for { i }/{ c } : { d.chrono } ...", 1)
            getdce = merger.handleDCE(d)
            if getdce:
                files_downloaded += 1
                helper.printMessage('INFO', 'w.dceify', f"◀◀ DCE download for { d.chrono } was successfull.")
            else:
                files_failed += 1
                helper.printMessage('WARN', 'w.dceify', f"⬢⬢⬢⬢ Something went wrong whith DCE download for { d.chrono }.")

            hceed = files_downloaded + files_failed
            if hceed > 0:
                if hceed % C.BURST_LENGTH == 0:
                    helper.printMessage('DEBUG', 'w.dceify', f"Sleeping << DCE: { files_downloaded } success + { files_failed } fails = { hceed }. Burst is { C.BURST_LENGTH }.", 1)
                    helper.printMessage('INFO', 'w.dceify', "⧎⧎⧎ Sleeping for a while ⧎⧎⧎", 1)
                    helper.sleepRandom(C.SLEEP_BUR_MIN, C.SLEEP_BUR_MAX, f"Pausing after a {C.BURST_LENGTH} burst")
    except Exception as xc:
        helper.printMessage('ERROR', 'w.dceify', f"⬢⬢⬢ Exception while handling DCE files: { xc } ", 1)
        traceback.print_exc()
        
    return files_downloaded, files_failed

def resultify(back_days=C.PORTAL_RES_PAST_DAYS):

    results_saved, results_searched = 0, 0
    helper.printMessage('INFO', 'w.resultify', f"▶▶▶▶▶ Started handling Tenders Results ...", 2, 0)
    assa = timezone.now().date()
    assenn = assa - timedelta(days=back_days)

    tenders = Tender.objects.filter(
        deadline__date__lte=assa,
        deadline__date__gte=assenn,
        openings__isnull=True,
        has_minutes=False,
        ).order_by(
            'chrono',
            'deadline',
        )
    count = tenders.count()

    i = 0
    for tender in tenders:
        i += 1
            
        helper.printMessage('INFO', 'w.resultify', f"▷▷▷ Getting results for item { i }/{ count }", 1)
        result = getter.getMinutes(tender.chrono, tender.acronym)
        if result and result != {}:
            helper.printMessage('INFO', 'w.resultify', f"◀◀◀ Minutes found for item { i }/{ count }")
            try:
                if merger.mergeResults(result) == 0:
                    results_saved += 1
                    bc = len(result.get("bidders", []))
                    helper.printMessage('INFO', 'w.resultify', f"\tSaved Minutes (bidders: { bc }) for item { i }/{ count }")
            except Exception as xc : 
                helper.printMessage('ERROR', 'w.resultify', f"\tError saving Minutes for item { i }/{ count }")
                helper.printMessage('DEBUG', 'w.resultify', f"Received object: \n{ result }\n")
                helper.printMessage('DEBUG', 'w.resultify', f"Raised Exception: \n{ xc }\n")
                traceback.print_exc()
        else:
            helper.printMessage('INFO', 'w.resultify', f"◁◁◁ No Minutes found for item { i }/{ count }")

        if i % C.BURST_LENGTH == 0: 
            helper.sleepRandom(C.SLEEP_BUR_MIN, C.SLEEP_BUR_MAX, f"Pausing after a { C.BURST_LENGTH } burst")

    helper.printMessage('INFO', 'w.resultify', f"◀◀◀◀◀ Saved Results for {results_saved} Tenders.", 2, 0)
    return results_saved, i


def do_the_work():

    started_time = timezone.now()

    ##### Proudly let the magic happen
    helper.printBanner()
    helper.printMessage('INFO', 'worker', "▶▷▶▷ The unlazy worker started working ◁◀◁◀", 0, 0)
    
    ###################################

    # VERBOSITY = 2
    IMPORT_LINKS = False
    REFRESH_EXISTING = True
    SKIP_DCE = False
    GET_RESULTS = True
    GET_BDCS = True
    
    parser = argparse.ArgumentParser()
    parser.add_argument('--level', type=str, required=False, help='debug or trace for more verbose output.')
    parser.add_argument('--links', type=str, required=False, help='import to use already saved links.')
    parser.add_argument('--found', type=str, required=False, help='refresh to refresh existing items.')
    parser.add_argument('--dce',   type=str, required=False, help='DCE files download.')
    parser.add_argument('--results', type=str, required=False, help='Get Awarding results. Skipped if set to `ignore`, scraped otherwise.')
    parser.add_argument('--bdcs',   type=str, required=False, help='Crawl Purchase orders. Set to `get` to crawl.')

    args = parser.parse_args()
    # if args.level: 
    #     level = args.level.upper()
    #     if level in C.LOGS_LEVELS:
    #         VERBOSITY = C.LOGS_LEVELS[level]

    if args.links: IMPORT_LINKS = args.links.lower() == "import"
    if args.found: REFRESH_EXISTING = args.found.lower() == "refresh"
    if args.dce: SKIP_DCE = args.dce.lower() != "download"
    if args.results: GET_RESULTS = args.results.lower() == "get"
    if args.bdcs: GET_BDCS = args.bdcs.lower() == "get"
    ###################################

    logging_level = next((key for key, val in C.LOGS_LEVELS.items() if val == C.VERBOSITY), "None")
    links_source  = 'Import' if IMPORT_LINKS else 'Crawl'
    found_items  = 'Refresh' if REFRESH_EXISTING else 'Skip'
    files_action  = 'Skip' if SKIP_DCE else 'Download'
    results_action = 'Get' if GET_RESULTS else 'Skip'
    crawl_bdcs = 'Get' if GET_BDCS else 'Skip'

    arg_log = f"\n\t\tLogging: { logging_level }"
    arg_fnd = f"\n\t\tFound items: { found_items }"
    arg_src = f"\n\t\tLinks source: { links_source }"
    arg_dce = f"\n\t\tFiles: { files_action  }"
    arg_res = f"\n\t\tResults: { results_action  }"
    arg_bdc = f"\n\t\tP.Orders: { crawl_bdcs  }"

    helper.printMessage('INFO', 'worker', f"Arguments: {arg_log}, {arg_src}, {arg_fnd}, {arg_dce}, {arg_res}, {arg_bdc}", 0, 0)

    ##### Collect the list of links to handle
    links = linkify(links_source=='Import', found_items=='Refresh', C.PORTAL_DDL_PAST_DAYS)
    helper.printMessage('INFO', 'worker', f"◀◀◀ Finished getting {len(links)} links.", 0)

    ##### Get the Tenders data
    tenders_created, tenders_updated, saving_errors = tenderify(links, found_items=='Refresh', files_action=='Skip', results_action=='Get')
    helper.printMessage('INFO', 'worker', f"◀◀◀ Finished saving tenders data.", 0)

    ##### Handle Purchase Orders
    if crawl_bdcs == 'Get':
        bdcify(C.PORTAL_DDL_PAST_DAYS, found_items=='Refresh', results_action=='Get')
        helper.printMessage('INFO', 'worker', f"◀◀◀ Finished saving PO's data.", 0)

    ##### Take care of DCE files
    files_downloaded, files_failed = 0, 0
    if files_action=='Skip': helper.printMessage('INFO', 'worker', "◆◆◆◆◆ SKIP_DCE set. Skipping DCE files ◆◆◆◆◆", 1)
    else: files_downloaded, files_failed = dceify()

    ##### Get Tenders results:
    results_saved, results_searched = 0, 0
    if results_action != 'Get': 
        helper.printMessage('INFO', 'worker', "◆◆◆◆◆ SKIP_RESULTS set. Skipping Results digests ◆◆◆◆◆", 1)
    else:
        results_saved, results_searched = resultify()

    ##### Keep track of update times
    finished_time = timezone.now()

    ##### Show a digest
    work_duration = finished_time - started_time
    helper.printMessage('INFO', 'worker', f"⇉⇉⇉ Created {tenders_created}, updated {tenders_updated} Tenders.", 3)
    helper.printMessage('INFO', 'worker', f"⇉⇉⇉ Downloaded {files_downloaded} DCE files, {files_failed} downloads failed.")
    helper.printMessage('INFO', 'worker', f"⇉⇉⇉ Scanned {results_searched}, saved {results_saved} Tenders results.")
    helper.printMessage('INFO', 'worker', f"⇉⇉⇉ That took our unlazy worker { work_duration }.")
    helper.printMessage('INFO', 'worker', f"▶▷▶▷▶▷▶▷▶▷ The unlazy worker is done working ◀◁◀◁◀◁◀◁◀◁", 1, 0)


if __name__ == '__main__':
    do_the_work()

