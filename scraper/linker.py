import csv
import json
import os
import re
import random
import traceback
from datetime import timedelta
from django.utils import timezone
from datetime import datetime

from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs

from urllib.parse import urljoin
import requests

from base.models import Tender, Link, Parkour, Machine
from scraper import constants as C
from scraper import helper


# TODO: Look at these sites too:

sites = [
    {
        "acronym": "PMMP", 
        "name"   : "Portail Marocains des Marchés Publics", 
        "index"  : "https://www.marchespublics.gov.ma/index.php", 
        "tenders": "https://www.marchespublics.gov.ma/index.php?page=entreprise.EntrepriseAdvancedSearch&searchAnnCons", 
    },
    {
        "acronym": "ADM", 
        "name"   : "Autoroutes Du Maroc", 
        "index"  : "https://achats.adm.co.ma/index.php", 
        "tenders": "https://achats.adm.co.ma/index.php?page=entreprise.EntrepriseAdvancedSearch&searchAnnCons", 
    },
    {
        "acronym": "ANP", 
        "name"   : "Agence Nationale des Ports", 
        "index"  : "https://www.anp.org.ma", 
        "tenders": "https://www.anp.org.ma/fr/services/appels-offres", 
    },
]


def build_session():
    session = requests.Session()
    session.headers.update({
        "User-Agent": helper.getUa(),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
    })
    return session

def extract_form_state(html, form_selector = "form"):    
    soup = BeautifulSoup(html, "html.parser")
    form = soup.select_one(form_selector) or soup.find("form")
    if not form:
        raise ValueError("No <form> element found in response HTML.")

    data: dict[str, str] = {}
    for inp in form.find_all(["input", "select", "textarea"]):
        name = inp.get("name")
        if not name:
            continue
        if inp.get("disabled"):
            continue

        tag = inp.name
        inp_type = (inp.get("type") or "").lower()

        if tag == "select":
            selected = inp.find("option", selected=True) or inp.find("option")
            if selected:
                data[name] = selected.get("value", selected.get_text(strip=True))
        elif inp_type in ("checkbox", "radio"):
            if inp.has_attr("checked"):
                data[name] = inp.get("value", "on")
        elif inp_type not in ("submit", "button", "image", "reset"):
            data[name] = inp.get("value", "")

    action = form.get("action") or ""
    return action, data

def parse_links_from_soup(soup, page_num, pages):
    helper.printMessage('DEBUG', 'l.pg2Links', f'### Looking at page {page_num:02}/{pages}...')
    links = []
    try:
        i = 0
        # list_body_xpath = "/html/body/form/div[3]/div[1]/div[1]/div[6]/div[1]"
        # list_body = driver.find_element(By.XPATH, list_body_xpath)

        # list_body_html = list_body.get_attribute("innerHTML")
        # soup = BeautifulSoup(list_body_html, "html.parser")

        rows = [
            div for div in soup.find_all('div', class_='contentColumn') 
            if len(div.get('class', [])) == 1
        ]
        rows_count = len(rows)
        helper.printMessage('DEBUG', 'l.pg2Links', f'Found {rows_count} items on page {page_num:02}.')

        for row in rows:
            i += 1
            helper.printMessage('TRACE', 'l.pg2Links', f'\tLooking at row #{i:03}/{rows_count:03} in page {page_num:02}...')
            try:
                chrono = None
                acronym = None
                published = None
                has_enviro = None
                onclick_value = row.get('onclick', '')
                match = re.search(r'location\.href\s*=\s*["\']([^"\']+)["\']', onclick_value)
                if match:
                    url = match.group(1)
                    parsed_url = urlparse(url)
                    params = parse_qs(parsed_url.query)
                    chrono = params.get('refConsultation', [None])[0]
                    acronym = params.get('orgAcronyme', [None])[0]
                    
                has_enviro = bool(row.find('img', src='ressources/eco.png'))

                link = {
                    "chrono": chrono,
                    "acronym": acronym,
                    "published": published,
                    "has_enviro": has_enviro,
                }
                links.append(link)
                helper.printMessage('TRACE', 'l.pg2Links', f'\tGot link {i:02}@{page_num:02}/{pages} = {chrono}.')
                helper.printMessage('TRACE', 'l.pg2Links', f'\tLink data: {link}.')

            except Exception as xc:
                helper.printMessage('ERROR', 'l.pg2Links', f'Could not get link for {page_num:02}.{i:02}', 1, 2)
                traceback.print_exc()

    except Exception:
        helper.printMessage('ERROR', 'l.pg2Links', f'Exception while getting links from page {page_num:02}/{pages}', 1, 2)
        traceback.print_exc()

    lll = '' 
    for l in links:
        lll += l.get('chrono') + ', '
    # print(12*"+")
    # print(lll)
    # print(12*"+")

    helper.printMessage('INFO', 'l.pg2Links', f'=== Got {len(links)} links from page {page_num:02}/{pages}')
    
    return links

def parkourify(started):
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
        if created: helper.printMessage('INFO', 'l.park', f'Created Machine info: {machine_info['hostname']}')
        else: helper.printMessage('INFO', 'l.park', f'Machine info already exists: {machine_info['hostname']}', 1)

        parkour = Parkour.objects.create(started       = started, finished      = timezone.now(), machine       = machine, page_length   = C.LINES_PER_PAGE,)
        if parkour: helper.printMessage('DEBUG', 'l.park', 'Created Parkour record.')
        else: helper.printMessage('ERROR', 'l.park', 'Errors occurred while creating Parkour record.')

    except Exception as e: helper.printMessage('ERROR', 'l.park', f'Error while handling Machine info: {str(e)}', 2,2)



def mergeLinks(links=[], parkour=None):
    ll = len(links)
    helper.printMessage('DEBUG', 'l.mergeLinks', f'Started merging { ll } link ...')

    raw_instances = [Link(**item) for item in links]
    instances = list({obj.chrono: obj for obj in raw_instances}.values())
    clinked = Link.objects.bulk_create(
            instances,
            update_conflicts=True,
            unique_fields=["chrono"],
            update_fields=["published", "acronym", "has_enviro"]
        )
    helper.printMessage('TRACE', 'l.mergeLinks', f'+++ Created/updated Links: { len(clinked) }.')
    return clinked

def db2Links(back_days=1):
    helper.printMessage('INFO', 'l.db2Links', f'Getting links for saved items, deadline from { back_days } days back ...', 1)
    assa = timezone.now()
    dt_ddl_start = assa - timedelta(days=back_days)
    saved_tenders = Tender.objects.filter(deadline__gte=dt_ddl_start).order_by('deadline')
    helper.printMessage('DEBUG', 'l.db2Links', f'Found { saved_tenders.count() } eligible saved items', 1)
    links = []
    for tender in saved_tenders:
        links.append({
            "chrono": tender.chrono,
            "acronym": tender.acronym,
            # "published": tender.published.strftime('%d/%m/%Y'),
            "published": tender.published,
            "has_enviro": tender.has_enviro,
        })
    helper.printMessage('DEBUG', 'l.db2Links', f'Constructed { len(links) } link items', 1)

    return links

def getLinks(back_days= 30, timeout= 120):
    started = timezone.now()

    base_url = f"{C.SITE_INDEX}?page=entreprise.EntrepriseAdvancedSearch&searchAnnCons"
    session = build_session()

    helper.printMessage('DEBUG', 'l.getLinks', 'Getting the search form ...', 1)
    resp = session.get(base_url, timeout=timeout)
    resp.raise_for_status()
    helper.printMessage('TRACE', 'l.getLinks', f'Search form returned code {resp.status_code}')
    
    action, payload = extract_form_state(resp.text)
    post_url = urljoin(resp.url, action)

    assa = timezone.now().date()

    ddl_dt_start = assa - timedelta(days=back_days)
    ddl_dt_end   = assa + timedelta(days=500)
    pub_dt_start = assa - timedelta(days=3650)
    pub_dt_end   = assa

    ddl_start_str = ddl_dt_start.strftime("%d/%m/%Y")
    ddl_end_str = ddl_dt_end.strftime("%d/%m/%Y")
    pub_start_str = pub_dt_start.strftime("%d/%m/%Y")
    pub_end_str = pub_dt_end.strftime("%d/%m/%Y")

    range_pub = f"\n\t\tPublished:\t{pub_start_str} --> {pub_end_str}"
    range_ddl = f"\n\t\tDeadline:\t{ddl_start_str} --> {ddl_end_str}"

    helper.printMessage('DEBUG', 'l.getLinks', f'Using date ranges: {range_pub}, {range_ddl}', 1)
    helper.printMessage('DEBUG', 'l.getLinks', 'Filling in and posting the search form ...', 1)

    payload["ctl0$CONTENU_PAGE$AdvancedSearch$dateMiseEnLigneStart"] = ddl_start_str
    payload["ctl0$CONTENU_PAGE$AdvancedSearch$dateMiseEnLigneEnd"] = ddl_end_str
    payload["ctl0$CONTENU_PAGE$AdvancedSearch$dateMiseEnLigneCalculeStart"] = pub_start_str
    payload["ctl0$CONTENU_PAGE$AdvancedSearch$dateMiseEnLigneCalculeEnd"] = pub_end_str

    payload["ctl0$CONTENU_PAGE$AdvancedSearch$lancerRecherche"] = "Lancer la recherche"
    payload["PRADO_POSTBACK_TARGET"] = "ctl0$CONTENU_PAGE$AdvancedSearch$lancerRecherche"

    resp = session.post(post_url, data=payload, headers={"Referer": resp.url}, timeout=timeout,)
    resp.raise_for_status()
    helper.printMessage('TRACE', 'l.getLinks', f'Form submission returned code {resp.status_code}')

    action, payload = extract_form_state(resp.text)
    post_url = urljoin(resp.url, action)

    helper.printMessage('DEBUG', 'l.getLinks', f'Setting page size to {C.LINES_PER_PAGE} ...', 1)
    page_size_name = "ctl0$CONTENU_PAGE$resultSearch$listePageSizeTop"

    if page_size_name in payload:
        payload[page_size_name] = str(C.LINES_PER_PAGE)
        resp = session.post(post_url, data=payload, headers={"Referer": resp.url}, timeout=timeout,)
        resp.raise_for_status()
        helper.printMessage('TRACE', 'l.getLinks', f'Page size setting returned code {resp.status_code}')

    helper.printMessage('DEBUG', 'l.getLinks', 'Reading pages and items count ...', 1)
    soup = BeautifulSoup(resp.text, "html.parser")
    pages_el = soup.find(id="ctl0_CONTENU_PAGE_resultSearch_nombrePageTop")
    count_el = soup.find(id="ctl0_CONTENU_PAGE_resultSearch_nombreElement")

    pages = int(pages_el.get_text(strip=True)) if pages_el else 1
    expected_count = int(count_el.get_text(strip=True)) if count_el else 0
    helper.printMessage('DEBUG', 'l.getLinks', f'Found {expected_count} items in {pages} pages.', 1)

    links = []
    page_num = 1

    while True:
        helper.printMessage('DEBUG', 'l.getLinks', f'Looking at page {page_num:02}/{pages} ...', 1)
        links.extend(parse_links_from_soup(soup, page_num, pages))
        page_input = soup.find(id="ctl0_CONTENU_PAGE_resultSearch_numPageTop")
        next_btn = soup.find(id="ctl0_CONTENU_PAGE_resultSearch_PagerTop_ctl2")

        if not next_btn:
            break

        action, payload = extract_form_state(resp.text)
        post_url = urljoin(resp.url, action)

        btn_name = next_btn.get("name")
        payload[btn_name] = next_btn.get("value") or next_btn.get_text(strip=True) or "Next"

        payload["PRADO_POSTBACK_TARGET"] = "ctl0$CONTENU_PAGE$resultSearch$PagerTop$ctl2"

        page_num += 1
        resp = session.post(post_url, data=payload, headers={"Referer": resp.url}, timeout=timeout,)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

    if expected_count and len(links) != expected_count: print(f"Discrepancy: got {len(links)} links, expected {expected_count}")

    parkourify(started)

    return links
