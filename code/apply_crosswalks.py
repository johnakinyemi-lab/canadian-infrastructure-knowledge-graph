#!/usr/bin/env python3
"""Organization and place crosswalks, additive layer over closure graph.

Recorded labels are preserved. New predicates (documented here and in report):
  ca:canonicalOrganization  recorded Organization -> canonical Organization
  ca:canonicalName          canonical Organization/Place -> preferred label text
  ca:operatorType           entity -> category value where operator field held a category
  ca:canonicalPlace         recorded Place -> canonical Place
  ca:placeType              Place -> municipality/township/community/region/county/
                            province/country/joint label/pilot scope/out-of-extent/unresolved
  ca:partOf                 Place -> containing Place where evidence supports it
  ca:crosswalkStatus        recorded node -> mapped/category/unresolved
No owl:sameAs. Ambiguous labels stay unresolved with explicit unknown.
"""
import csv, gzip, pathlib, re, collections
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT/"graph/graph-phase2-closure-public.ttl"
OUT = ROOT/"graph/graph-phase2-crosswalk-public.ttl"
NS = "https://id.example.ca/infra/"

# recorded label -> (canonical name, mapping type, rationale, confidence)
ORG = {
 "KITCHENER":("City of Kitchener","variant label","Uppercase city name in Kitchener custodian records; City of Kitchener label also present","high"),
 "City of Kitchener":("City of Kitchener","exact label retained","Canonical form","high"),
 "Kitchener":("City of Kitchener","variant label","City name as operator","high"),
 "Waterloo":("City of Waterloo","variant label","City name as operator in Waterloo records; not the university or region, which have distinct labels","high"),
 "WATERLOO":("City of Waterloo","variant label","Uppercase variant","high"),
 "City of Waterloo":("City of Waterloo","exact label retained","Canonical form","high"),
 "CITY OF WATERLOO":("City of Waterloo","variant label","Uppercase variant","high"),
 "City of Waterloo Property":("City of Waterloo","variant label","Municipal property function of the City of Waterloo recorded as operator","high"),
 "CAMBRIDGE":("City of Cambridge","variant label","Uppercase city name","high"),
 "City of Cambridge":("City of Cambridge","exact label retained","Canonical form","high"),
 "CITY OF GUELPH":("City of Guelph","variant label","Uppercase variant","high"),
 "City of Guelph":("City of Guelph","exact label retained","Canonical form","high"),
 "REGION":("Region of Waterloo","variant label","Regional records in Waterloo Region datasets","high"),
 "REGION OF WATERLOO":("Region of Waterloo","variant label","Uppercase variant","high"),
 "Region of Waterloo":("Region of Waterloo","exact label retained","Canonical form","high"),
 "Province of Ontario":("Province of Ontario","exact label retained","Canonical form","high"),
 "PROVINCE OF ONTARIO":("Province of Ontario","variant label","Uppercase variant","high"),
 "PROVINCE":("Province of Ontario","variant label","Provincial records in Ontario datasets","high"),
 "Ontario":("Province of Ontario","variant label","Province name as operator","high"),
 "GRCA":("Grand River Conservation Authority","acronym expansion","Conservation authority for the Grand River watershed","high"),
 "WRDSB":("Waterloo Region District School Board","acronym expansion","Public school board for Waterloo Region","high"),
 "WCDSB":("Waterloo Catholic District School Board","acronym expansion","Catholic school board for Waterloo Region; full form also present with operating-as suffix","high"),
 "Waterloo Catholic District School Board o/a Spots for Tots":("Waterloo Catholic District School Board","variant label","Operating-as programme suffix removed for canonical organization","high"),
 "UGDSB":("Upper Grand District School Board","acronym expansion","Public school board covering Guelph and Wellington","high"),
 "UW":("University of Waterloo","acronym expansion","Campus road records in Waterloo labelled UW CAMPUS LANE and RING RD","high"),
 "University of Waterloo":("University of Waterloo","exact label retained","Canonical form","high"),
 "CONSEIL SCOLAIRE VIAMONDE":("Conseil scolaire Viamonde","variant label","Case-normalized French public school board name","high"),
 "NORTH DUMFRIES":("Township of North Dumfries","variant label","Township name as operator","high"),
 "Township of North Dumfries":("Township of North Dumfries","exact label retained","Canonical form","high"),
 "Wilmot":("Township of Wilmot","variant label","Township name as operator","high"),
 "TOWNSHIP OF WILMOT":("Township of Wilmot","variant label","Uppercase variant","high"),
 "Township of Wilmot":("Township of Wilmot","exact label retained","Canonical form","high"),
 "Township of Woolwich":("Township of Woolwich","exact label retained","Canonical form","high"),
 "Township of Wellesley":("Township of Wellesley","exact label retained","Canonical form","high"),
 "Township of Puslinch":("Township of Puslinch","exact label retained","Canonical form","high"),
 "County of Wellington":("County of Wellington","exact label retained","Canonical form","high"),
 "County of Brant":("County of Brant","exact label retained","Canonical form","high"),
 "Region Of Waterloo Library":("Region of Waterloo Library","variant label","Case-normalized regional library system","high"),
 "Region of Waterloo Camps":("Region of Waterloo","variant label","Regional programme recorded as operator","medium"),
 "MINISTRY OF HEALTH":("Ontario Ministry of Health","variant label","Provincial health records; Ontario context","medium"),
 "Ministry of Natural Resources  Snow Surveys":("Ontario Ministry of Natural Resources snow survey network","variant label","Monitoring programme label, spacing normalized","medium"),
 "Ministry of Natural Resources Snow Network for Ontario Wildlife":("Ontario Ministry of Natural Resources snow survey network","variant label","Same provincial snow monitoring programme family","medium"),
 "Federal Provincial Cost Share Agreement for Hydrometric Monitoring":("Federal-Provincial Cost Share Agreement for Hydrometric Monitoring","exact label retained","Monitoring agreement as recorded operator","high"),
 "Federal Provincial Cost Share Agreement for Hydrometric Monitoring-disconti":("Federal-Provincial Cost Share Agreement for Hydrometric Monitoring","variant label","Truncated label, discontinued suffix","high"),
 "Meterological Service of Canada Monitoring Network":("Meteorological Service of Canada Monitoring Network","variant label","Spelling corrected, recorded label preserved as evidence","high"),
 "Parks Canada Agency":("Parks Canada","variant label","Federal agency preferred name","high"),
 "National Defence":("Department of National Defence","variant label","Federal department recorded by short name","medium"),
 "The Conestoga College Institute of Technology and Advanced Learning":("Conestoga College","variant label","Legal name shortened to preferred name","high"),
 "Province of Ontario, Public Health Agency of Canada":("Province of Ontario and Public Health Agency of Canada","joint label","Two operators recorded in one field; kept joint, not split without evidence","medium"),
}
CATEGORY = {  # label -> operator type value
 "Private":"private","PRIVATE":"private","Public":"public",
 "SCHOOL BOARD":"school board","PUBLIC SCHOOL BOARD":"public school board",
 "PUBLIC SCHOOLBOARD":"public school board","CATHOLIC SCHOOLBOARD":"Catholic school board",
 "SEPARATE SCHOOL BOARD":"separate school board","Catholic":"Catholic",
 "French Catholic":"French Catholic","French Public":"French public",
 "PRIVATE SCHOOL":"private school","PUBLIC POST-SECONDARY":"public post-secondary",
 "COLLEGE":"college","UNIVERSITY":"university","UNKNOWN":"unknown","OTHER":"other",
 "FEDERAL GOVERNMENT":"federal government",
}
UNRESOLVED_ORG = {
 "HYDRO":"Specific electricity utility not named; hydro corridor records could belong to more than one utility or the city. Left unresolved, never guessed.",
 "CDESCRW":"French Catholic school board acronym in Cambridge school records; exact legal expansion not verified from source. Left unresolved.",
 "CSV":"French school board acronym in Guelph school records; exact legal expansion not verified from source. Left unresolved.",
 "FPB":"School board acronym in Guelph school records; expansion not verified. Left unresolved.",
 "Test Head Office - Do Not Use":"Test record label in source data; not an operator. Flagged for custodian data quality, left unresolved.",
 "KITCHENER/GRCA":"Joint operator label; split of responsibility not evidenced. Kept unresolved joint.",
 "KITCHENER/REGION":"Joint operator label; split not evidenced. Kept unresolved joint.",
 "KITCHENER/PRIVATE":"Joint city and private label; split not evidenced. Kept unresolved joint.",
 "KITCHENER/HYDRO":"Joint city and utility label; utility unnamed. Kept unresolved joint.",
 "REGION/HYDRO":"Joint region and utility label; utility unnamed. Kept unresolved joint.",
}
# place label -> (canonical, type, part-of canonical or "", rationale, confidence)
PLACE = {
 "Kitchener":("Kitchener","municipality","Region of Waterloo","City in Waterloo Region","high"),
 "Waterloo":("Waterloo","municipality","Region of Waterloo","City in Waterloo Region","high"),
 "Cambridge":("Cambridge","municipality","Region of Waterloo","City in Waterloo Region","high"),
 "Guelph":("Guelph","municipality","","Single-tier city; Wellington County interfaces recorded separately","high"),
 "GUELPH":("Guelph","municipality","","Uppercase variant","high"),
 "Region of Waterloo":("Region of Waterloo","region","Ontario","Upper-tier regional municipality; regional service scope","high"),
 "Canada":("Canada","country","","Aggregate national condition assessments","high"),
 "Ontario":("Ontario","province","Canada","Aggregate provincial condition assessments","high"),
 "Pilot area":("Pilot area","pilot scope","","Study geography scope for hazard and monitoring records","high"),
 "Kitchener/Waterloo":("Kitchener/Waterloo","joint label","Region of Waterloo","Joint source label across the two cities","high"),
 "Waterloo/Kitchener":("Kitchener/Waterloo","joint label","Region of Waterloo","Reversed joint label normalized","high"),
 "Kitchener/Cambridge":("Kitchener/Cambridge","joint label","Region of Waterloo","Joint source label","high"),
 "Waterloo/Woolwich":("Waterloo/Woolwich","joint label","Region of Waterloo","Joint source label","high"),
 "Woolwich/Cambridge":("Woolwich/Cambridge","joint label","Region of Waterloo","Joint source label","high"),
 "Kitchener/Wilmot":("Kitchener/Wilmot","joint label","Region of Waterloo","Joint source label","high"),
 "Oxford":("Oxford County","county","Ontario","Adjacent county spillover, out of pilot extent, retained and flagged","high"),
 "Wellington":("County of Wellington","county","Ontario","County containing townships around Guelph","high"),
 "Brant":("County of Brant","county","Ontario","Adjacent county spillover","high"),
 "Perth":("Perth County","county","Ontario","Adjacent county spillover","high"),
 "Woolwich":("Woolwich","township","Region of Waterloo","Township in Waterloo Region","high"),
 "Wilmot":("Wilmot","township","Region of Waterloo","Township in Waterloo Region","high"),
 "Wellesley":("Wellesley","township","Region of Waterloo","Township in Waterloo Region","high"),
 "North Dumfries":("North Dumfries","township","Region of Waterloo","Township in Waterloo Region","high"),
 "Puslinch":("Puslinch","township","County of Wellington","Township in Wellington County","high"),
 "PUSLINCH":("Puslinch","township","County of Wellington","Uppercase variant","high"),
 "Guelph-Eramosa":("Guelph-Eramosa","township","County of Wellington","Township in Wellington County","high"),
 "GUELPH-ERAMOSA":("Guelph-Eramosa","township","County of Wellington","Uppercase variant","high"),
 "Centre Wellington":("Centre Wellington","township","County of Wellington","Township in Wellington County","high"),
 "CENTRE WELLINGTON":("Centre Wellington","township","County of Wellington","Uppercase variant","high"),
 "Wellington North":("Wellington North","township","County of Wellington","Township in Wellington County","high"),
 "WELLINGTON NORTH":("Wellington North","township","County of Wellington","Uppercase variant","high"),
 "Minto":("Minto","township","County of Wellington","Town in Wellington County","high"),
 "MINTO":("Minto","township","County of Wellington","Uppercase variant","high"),
 "Mapleton":("Mapleton","township","County of Wellington","Township in Wellington County","high"),
 "MAPLETON":("Mapleton","township","County of Wellington","Uppercase variant","high"),
 "Erin":("Erin","township","County of Wellington","Town in Wellington County","high"),
 "ERIN":("Erin","township","County of Wellington","Uppercase variant","high"),
 "Halton Hills":("Halton Hills","municipality","Ontario","Adjacent municipality spillover","high"),
 "Brantford":("Brantford","municipality","Ontario","Adjacent city spillover","high"),
 "Hamilton":("Hamilton","municipality","Ontario","Adjacent city spillover","high"),
 "Stratford":("Stratford","municipality","Ontario","Adjacent city spillover","high"),
 "Brampton":("Brampton","municipality","Ontario","Adjacent city spillover","high"),
 "Elmira":("Elmira","community","Woolwich","Community in Woolwich Township","high"),
 "Ayr":("Ayr","community","North Dumfries","Community in North Dumfries Township","high"),
 "New Hamburg":("New Hamburg","community","Wilmot","Community in Wilmot Township","high"),
 "Breslau":("Breslau","community","Woolwich","Community in Woolwich Township","high"),
 "Baden":("Baden","community","Wilmot","Community in Wilmot Township","high"),
 "St. Jacobs":("St. Jacobs","community","Woolwich","Community in Woolwich Township","high"),
 "Saint Jacobs":("St. Jacobs","community","Woolwich","Spelled-out variant of St. Jacobs","high"),
 "Fergus":("Fergus","community","Centre Wellington","Community in Centre Wellington","high"),
 "Elora":("Elora","community","Centre Wellington","Community in Centre Wellington","high"),
 "Maryhill":("Maryhill","community","Woolwich","Community in Woolwich Township","high"),
 "Paris":("Paris","community","County of Brant","Community in Brant County spillover","high"),
 "Tavistock":("Tavistock","community","Oxford County","Community in Oxford County spillover","high"),
 "Acton":("Acton","community","Halton Hills","Community in Halton Hills spillover","high"),
 "Linwood":("Linwood","community","Wellesley","Community in Wellesley Township","high"),
 "Conestogo":("Conestogo","community","Woolwich","Community in Woolwich Township","high"),
 "New Dundee":("New Dundee","community","Wilmot","Community in Wilmot Township","high"),
 "Haysville":("Haysville","community","Wilmot","Community in Wilmot Township","medium"),
 "St Clements":("St. Clements","community","Wellesley","Community in Wellesley Township","high"),
 "Clements":("St. Clements","community","Wellesley","Shortened variant of St. Clements","medium"),
 "Bloomingdale":("Bloomingdale","community","Woolwich","Community in Woolwich Township","high"),
 "Arthur":("Arthur","community","Wellington North","Community in Wellington North","high"),
 "Brunner":("Brunner","community","Perth County","Community spillover; containing municipality not verified","medium"),
 "West Drayton":("West Drayton","community","Mapleton","Community in Mapleton Township","medium"),
 "All":("All","unresolved","","Source value meaning all geographies; not a place. Left unresolved.","high"),
}

def esc(s): return s.replace("\\","\\\\").replace('"','\\"')

def main():
    orgs, places = {}, {}
    op, loc = collections.Counter(), collections.Counter()
    entity_org = []
    lines = SRC.read_text().splitlines()
    for line in lines:
        m = re.match(r'<'+NS+r'org/(O\d+)> a ca:Organization ; rdfs:label "(.*)"@en', line)
        if m: orgs[m.group(1)] = m.group(2)
        m = re.match(r'<'+NS+r'place/(P\d+)> a ca:Place ; rdfs:label "(.*)"@en', line)
        if m: places[m.group(1)] = m.group(2)
        em = re.match(r'<('+NS+r'entity/E\d+)>', line)
        for oid in re.findall(r'ca:operatedBy <'+NS+r'org/(O\d+)>', line):
            op[oid] += 1
            if em: entity_org.append((em.group(1), oid))
        for pid in re.findall(r'ca:locatedIn <'+NS+r'place/(P\d+)>', line):
            loc[pid] += 1
    # canonical node allocation: reuse recorded node whose label is canonical, else mint CO/CP
    org_by_label = {v: k for k, v in orgs.items()}
    place_by_label = {v: k for k, v in places.items()}
    canon_org, canon_place = {}, {}
    def org_node(name):
        if name not in canon_org:
            canon_org[name] = org_by_label.get(name) or f"CO{len(canon_org)+1:04d}"
        return canon_org[name]
    def place_node(name):
        if name not in canon_place:
            canon_place[name] = place_by_label.get(name) or f"CP{len(canon_place)+1:04d}"
        return canon_place[name]
    org_rows, place_rows, add = [], [], []
    for oid, label in sorted(orgs.items(), key=lambda kv: -op[kv[0]]):
        if label in CATEGORY:
            org_rows.append([oid,label,op[oid],"",CATEGORY[label],"category reclassification",
                "Category value recorded in operator field, not an organization; operator becomes explicit unknown", "high","category"])
            add.append(f'<{NS}org/{oid}> ca:crosswalkStatus "category" .')
        elif label in UNRESOLVED_ORG:
            org_rows.append([oid,label,op[oid],"","","unresolved",UNRESOLVED_ORG[label],"unresolved","unresolved"])
            add.append(f'<{NS}org/{oid}> ca:crosswalkStatus "unresolved" ; ca:explicitUnknown "canonicalOrganization" .')
        else:
            canon, mtype, why, conf = ORG.get(label,(label,"exact label retained","Recorded name retained as canonical; no variant evidence","high"))
            node = org_node(canon)
            org_rows.append([oid,label,op[oid],canon,"",mtype,why,conf,"mapped"])
            add.append(f'<{NS}org/{oid}> ca:canonicalOrganization <{NS}org/{node}> ; ca:crosswalkStatus "mapped" .')
    for name, node in sorted(canon_org.items()):
        if node.startswith("CO"):
            add.append(f'<{NS}org/{node}> a ca:Organization ; rdfs:label "{esc(name)}"@en ; ca:canonicalName "{esc(name)}" .')
        else:
            add.append(f'<{NS}org/{node}> ca:canonicalName "{esc(name)}" .')
    # entity operatorType for category operators
    cat_ids = {oid for oid,l in orgs.items() if l in CATEGORY}
    for ent, oid in entity_org:
        if oid in cat_ids:
            add.append(f'<{ent}> ca:operatorType "{esc(CATEGORY[orgs[oid]])}" ; ca:explicitUnknown "operator" .')
    for pid, label in sorted(places.items(), key=lambda kv: -loc[kv[0]]):
        canon, ptype, partof, why, conf = PLACE.get(label,(label,"unresolved","","Place type not verified; left unresolved","unresolved"))
        node = place_node(canon)
        place_rows.append([pid,label,loc[pid],canon,ptype,partof,why,conf])
        add.append(f'<{NS}place/{pid}> ca:canonicalPlace <{NS}place/{node}> ; ca:placeType "{ptype}" ; ca:crosswalkStatus "{"unresolved" if ptype=="unresolved" else "mapped"}" .')
        if partof:
            add.append(f'<{NS}place/{node}> ca:partOf <{NS}place/{place_node(partof)}> .')
    for name, node in sorted(canon_place.items()):
        if node.startswith("CP"):
            add.append(f'<{NS}place/{node}> a ca:Place ; rdfs:label "{esc(name)}"@en ; ca:canonicalName "{esc(name)}" .')
        else:
            add.append(f'<{NS}place/{node}> ca:canonicalName "{esc(name)}" .')
    with open(ROOT/"processed/organization-crosswalk.csv","w",newline="") as f:
        w=csv.writer(f); w.writerow(["recorded_org_id","recorded_label","entity_count","canonical_organization","operator_type","mapping_type","rationale","confidence","status"]); w.writerows(org_rows)
    with open(ROOT/"processed/place-crosswalk.csv","w",newline="") as f:
        w=csv.writer(f); w.writerow(["recorded_place_id","recorded_label","entity_count","canonical_place","place_type","part_of","rationale","confidence"]); w.writerows(place_rows)
    header = ["# Crosswalk additive layer 2026-12-18: canonical organization and place typing.",
              "# Original closure triples preserved verbatim above this layer in file order after source content."]
    OUT.write_text(SRC.read_text().rstrip()+"\n"+"\n".join(header+add)+"\n")
    with gzip.open(str(OUT)+".gz","wt") as f: f.write(OUT.read_text())
    print("org rows",len(org_rows),"place rows",len(place_rows),"added lines",len(add))
    print("canonical orgs",len(canon_org),"canonical places",len(canon_place))
    # before/after counts
    before = collections.Counter({orgs[k]:v for k,v in op.items()})
    after = collections.Counter()
    for oid,label in orgs.items():
        if label in CATEGORY: after[f"(category: {CATEGORY[label]})"] += op[oid]
        elif label in UNRESOLVED_ORG: after[f"(unresolved: {label})"] += op[oid]
        else: after[ORG.get(label,(label,))[0]] += op[oid]
    print("BEFORE top",before.most_common(10)); print("AFTER top",after.most_common(15))
    muni = collections.Counter()
    for pid,label in places.items():
        canon,ptype,_,_,_ = PLACE.get(label,(label,"unresolved","","",""))
        if ptype=="municipality": muni[canon]+=loc[pid]
    print("MUNICIPALITIES ONLY",muni.most_common())
if __name__=="__main__": main()
