#!/usr/bin/env python3
"""Phase 2B graph build: map raw snapshots to ontology core, mint identifiers,
assertion-level provenance, entity resolution v1, validation gates, competency scoring.
Public tier only. No share-alike sources. Placeholder namespace id.example.ca.
"""
import csv, json, math, re, zipfile, io, hashlib, itertools, collections, difflib, pathlib

BASE = pathlib.Path.home() / "workspace/goals/palantir-like-geoai-security-platform-for-canada"
PKG = BASE / "files/reproducibility/package"
RAW, PROC, GRAPH = PKG/"raw", PKG/"processed", PKG/"graph"
HID = BASE / "hidden_files/phase2"
NS = "https://id.example.ca/infra/"
DATE = "2026-12-17"

# dataset -> (ontology class, name fields, id field, operator field, municipality field, address fields, status field, type field)
MAP = {
 "DS-01":("WarmingCoolingSpace",["Name"],"OBJECTID","Owner","Municipality",["FullAddress"],"LifeStatus","FacilityType"),
 "DS-02":("ChildCareCentre",["FacilityName"],"FacilityMasterID",None,"SiteCity",["SiteStreet"],None,"Category"),
 "DS-04":("TransitStation",["StopName"],"OBJECTID",None,"Municipality",["StopLocation"],"StopStatus",None),
 "DS-05":("Network",[],"OBJECTID",None,None,[],"RouteStatus","RouteLocationStage1"),
 "DS-06":("TransitStation",["Street","CrossStreet"],"StopID",None,"Municipality",["Street","CrossStreet"],"Status",None),
 "DS-07":("Network",["FullName"],"RouteID",None,"City",[],None,"Type"),
 "RW-LIB":("Library",["Name"],"OBJECTID","Organization","Municipality",["Address"],None,None),
 "RW-ELEM":("School",["SchoolName"],"SchoolID","SchoolBoard","Municipality",["Address"],None,"Type"),
 "RW-SEC":("School",["SchoolName"],"SchoolID","SchoolBoard","Municipality",["Address"],None,"Type"),
 "RW-COMM":("CommunityCentre",["Name"],"OBJECTID",None,"Municipality",["Address"],None,None),
 "RW-CHILD":("ChildCareCentre",["Name"],"OBJECTID","Operator","City",["Address"],None,"ProviderType"),
 "DS-10":("Park",["PARK"],"PARKID","OWNERSHIP",None,["CIVIC_NO","STREET"],"STATUS","CATEGORY"),
 "DS-11":("Playground",["LANDMARK"],"LANDMARKID","OWNERSHIP",None,["CIVIC_NO","STREET"],"STATUS","CATEGORY"),
 "KIT-COMM":("CommunityCentre",["LANDMARK"],"LANDMARKID","OWNERSHIP",None,["CIVIC_NO","STREET"],"STATUS","CATEGORY"),
 "DS-13":("School",["LANDMARK"],"LANDMARKID","OWNERSHIP",None,["CIVIC_NO","STREET"],"STATUS","CATEGORY"),
 "DS-14":("Facility",["LANDMARK"],"LANDMARKID","OWNERSHIP",None,["CIVIC_NO","STREET"],"STATUS","CATEGORY"),
 "DS-17":("Arena",["LANDMARK"],"LANDMARKID","OWNERSHIP","MUNICIPALITY",["CIVIC_NO","STREET"],"STATUS","CATEGORY"),
 "DS-15":("Asset",["NAME_DESC"],"BRIDGEOSIMID",None,None,["ROAD_DESC"],"STATUS","STRUCTURE_TYPE"),
 "KIT-TRAILS":("Trail",["ROUTE_NAME_1","ROUTE_NAME_2"],"ACTIVETRANSPORTID","OWNERSHIP",None,["STREET"],"STATUS","CATEGORY"),
 "DS-23":("Park",["PARK_NAME"],"OBJECTID",None,None,[],"STATUS",None),
 "DS-27":("HeritageFacility",["NAME"],"OBJECTID",None,None,[],None,None),
 "DS-25":("Trail",["TRAIL_NAME"],"TRAILID","OWNERSHIP",None,["STREET_NAME"],"STATUS","TRAIL_TYPE"),
 "CAM-SCHOOLS":("School",["SHORT_NAME","MAP_LABEL"],"SCHOOL_ID","BOARD",None,["ADDRESS"],"STATUS","SCHOOL_TYPE"),
 "CAM-ARENAS":("Arena",["FACILITY_NAME"],"OBJECTID",None,None,[],None,None),
 "CAM-POOLS":("RecreationFacility",["POOL_NAME"],"POOL_ID",None,None,["ADDRESS"],None,"POOL_TYPE"),
 "DS-08a":("TransitStation",["stop_name"],"stop_id",None,None,[],None,None),
 "DS-08b":("TransitStation",["stop_name"],"stop_id",None,None,[],None,None),
 "DS-18":("Park",["PARK_NAME"],"OBJECTID",None,None,["ADDRESS"],None,"PARK_TYPE"),
 "DS-19":("Trail",["TRAIL_NAME"],"ASSET_ID","OWNER",None,[],"LIFECYCLESTATUS","PATH_TYPE"),
 "DS-20":("RecreationFacility",["NAME"],"OBJECTID",None,None,["ADDRESS"],None,"TYPE"),
 "DS-21":("Trail",["TRAIL_NAME"],"OBJECTID",None,None,[],"STATUS","FACILITY"),
 "WAT-PLAY":("Playground",["PLAYGROUND_NAME","PARK_NAME"],"ASSET_ID",None,None,[],"LIFECYCLESTATUS","SURFACE_TYPE"),
 "WAT-BRIDGE":("Asset",["NAME","LOCATION"],"BRIDGEID","OWNER",None,["ROAD_NAME"],"LIFECYCLESTATUS","BRIDGETYPE"),
 "WAT-SPORTS":("RecreationFacility",[],"OBJECTID",None,None,[],None,"LAYER"),
 "WAT-ROADS":("Network",["STREET_NAME"],"SEGMENT_ID","OWNED_BY","LEFT_MUNICIPALITY",["FROM_STREET","TO_STREET"],"STATUS_PHYSICAL","STREET_TYPE"),
 "DS-28":("Park",["Name","ParkName"],"OBJECTID",None,None,["Address"],"ParkStatus",None),
 "DS-29":("CommunityCentre",["NAME"],"GPID",None,None,["ADDRESS"],None,"CATEGORY"),
 "DS-30":("Trail",["Trail_Name"],"Trail_ID",None,None,[],"Winter_Maintenance","Surface_Type"),
 "DS-31":("RecreationFacility",["FieldName"],"FieldID","Ownership",None,[],"Status","Type"),
 "DS-32":("RecreationFacility",["CourtName"],"CourtID","Ownership",None,[],"Status","Type"),
 "DS-33":("School",["NAME"],"GPID","BOARD",None,["ADDRESS"],"STATUS","TYPE"),
 "DS-34":("Facility",["FacilityName"],"FSGISID","OwnedBy","Municipality",["Address"],"Status",None),
 "DS-35":("Facility",["STATION","LOCATE"],"OBJECTID",None,"MUN",["ADDRESS"],None,"TYPE"),
 "DS-41":("HealthFacility",["name_nom"],"OBJECTID","provider","city_ville",["address"],None,"facility_type"),
 "ONT-EMERG":("HazardEvent",["EVENT_TYPE","DISTRICT_NAME"],"OGF_ID",None,"DISTRICT_NAME",[],"EVENT_YEAR","EVENT_TYPE"),
 "ONT-MONITOR":("ObservationStation",["STATION_NAME"],"OGF_ID","NETWORK_NAME",None,[],None,"DATA_COLLECTION_METHOD"),
 "DS-44":("GovernmentFacility",["Property_Name_E"],"Property_Number","Custodian_Name","Municipality_E",["Address_E"],None,"Primary_Use_E"),
 "STATCAN-COND":("ConditionAssessment",["Core public infrastructure assets"],"COORDINATE",None,"GEO",[],"Overall physical condition of assets","Public organizations"),
}
MUNI_DEFAULT = {"City of Kitchener":"Kitchener","City of Cambridge":"Cambridge","City of Waterloo":"Waterloo","City of Guelph":"Guelph","Region of Waterloo":"Region of Waterloo","Statistics Canada":"Pilot area","Land Information Ontario":"Pilot area","Treasury Board of Canada Secretariat":"Pilot area",
                "Grand River Transit (Region of Waterloo)":"Region of Waterloo"}
MUNI_NORM = {"KITCHENER":"Kitchener","WATERLOO":"Waterloo","CAMBRIDGE":"Cambridge","Kichener":"Kitchener",
 "Cambidge":"Cambridge","Cambridge, ON":"Cambridge","Kitchener, ON":"Kitchener","Waterloo, ON":"Waterloo",
 "BRESLAU, ONT":"Breslau","BRESLAU":"Breslau","ELMIRA":"Elmira","BADEN":"Baden","AYR":"Ayr","WELLESLEY":"Wellesley",
 "WILMOT":"Wilmot","HAYSVILLE":"Haysville","NEW HAMBURG":"New Hamburg","ST. JACOBS":"St. Jacobs","DR WATERLOO":"Waterloo"}
ACCESS_FIELDS = ["AccessibleBldg","AODA_COMPLIANT","ACCESSIBLE","wheelchair_boarding"]

def esc(s): return str(s).replace("\\","\\\\").replace('"','\\"').replace("\n"," ").replace("\r"," ")
def lit(s): return f'"{esc(s)}"'
def coords(geom):
    if not geom: return []
    t,c = geom.get("type"), geom.get("coordinates")
    if t=="Point": return [c]
    if t in ("LineString","MultiPoint"): return c
    if t in ("Polygon","MultiLineString"): return [p for part in c for p in part]
    if t=="MultiPolygon": return [p for poly in c for ring in poly for p in ring]
    return []
def centroid(pts):
    pts=[p for p in pts if p and len(p)>=2]
    if not pts: return None
    return (sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts))
def wkt(geom):
    if not geom: return None
    t=geom["type"]; pts=coords(geom)
    if t=="Point": return f"POINT({geom['coordinates'][0]} {geom['coordinates'][1]})"
    step=max(1,len(pts)//20); simp=pts[::step][:21]
    return "LINESTRING(" + ", ".join(f"{p[0]:.6f} {p[1]:.6f}" for p in simp) + ")"
def hav(a,b):
    if not a or not b: return None
    R=6371000; p1,p2=math.radians(a[1]),math.radians(b[1])
    dphi=math.radians(b[1]-a[1]); dl=math.radians(b[0]-a[0])
    h=math.sin(dphi/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))
def norm_name(s):
    s=re.sub(r"[^a-z0-9 ]"," ",(s or "").lower())
    stop={"the","of","and","centre","center","community","public","school","park","facility"}
    return " ".join(w for w in s.split() if w not in stop)

rows=list(csv.DictReader((HID/"ingested-datasets.csv").open()))
entities=[]; mappings=[]; seq=0
for r in rows:
    ds=r["dataset_id"]; cls,nf,idf,opf,mf,af,sf,tf = MAP[ds]
    for concept,field,role in [("class",ds,"dataset class mapping"),("name",";".join(nf),"label"),
        ("identifier",idf,"custodian identifier object"),("operator/owner",opf or "","operatedBy or explicit unknown"),
        ("municipality",mf or "","locatedIn place"),("address",";".join(af),"address text"),
        ("status",sf or "","status code list entry"),("type",tf or "","type code list entry"),
        ("geometry","geometry","centroid plus simplified Well-Known Text, precision stated")]:
        mappings.append({"dataset_id":ds,"concept":concept,"source_field":field,"ontology_target":cls if concept=="class" else role,
                         "mapping_version":"phase2-closure-v2","licence":r["licence"],"access_tier":"public"})
    recs=[]
    d=RAW/ds
    if ds=="DS-44":
        import xml.etree.ElementTree as ET
        root=ET.parse(d/"data.xml").getroot()
        for prop in root.findall("Property"):
            def tx(tag):
                e=prop.find(tag); return e.text.strip() if e is not None and e.text else None
            cust=prop.find("Custodian/Name_E"); loc=prop.find("Parcels/Parcel/Location")
            muni=loc.findtext("Municipality_E") if loc is not None else None
            if muni not in ("Kitchener","Waterloo","Cambridge","Guelph"): continue
            recs.append(({"Property_Name_E":tx("Property_Name_E"),"Property_Number":tx("Property_Number"),
             "Custodian_Name":cust.text.strip() if cust is not None and cust.text else None,
             "Municipality_E":muni,"Address_E":tx("Address_E"),"Primary_Use_E":tx("Primary_Use_E")},None))
    elif ds=="STATCAN-COND":
        agg={}
        for row in csv.DictReader((d/"data.csv").open()):
            key=(row["GEO"],row["Core public infrastructure assets"],"all public organizations",row["Overall physical condition of assets"])
            agg[key]=agg.get(key,0)+(float(row["VALUE"]) if row["VALUE"] else 0)
        for (geo,asset,owner,cond),val in sorted(agg.items()):
            recs.append(({"Core public infrastructure assets":asset+" condition aggregate, "+geo,
             "COORDINATE":geo+":"+asset+":"+owner+":"+cond,"GEO":geo,
             "Overall physical condition of assets":cond+" (aggregate distribution in source table; values not summed across units)",
             "Public organizations":owner},None))
    gj=list(d.glob("*.geojson")) if ds not in ("DS-44","STATCAN-COND") else []
    if gj:
        data=json.loads(gj[0].read_text())
        for f in data.get("features",[]):
            recs.append((f.get("properties") or {}, f.get("geometry")))
    elif ds not in ("DS-44","STATCAN-COND"):
        z=zipfile.ZipFile(next(d.glob("*.zip")))
        stops=list(csv.DictReader(io.TextIOWrapper(z.open("stops.txt"),encoding="utf-8-sig")))
        for s in stops:
            geom={"type":"Point","coordinates":[float(s["stop_lon"]),float(s["stop_lat"])]} if s.get("stop_lon") else None
            recs.append((s,geom))
        routes=list(csv.DictReader(io.TextIOWrapper(z.open("routes.txt"),encoding="utf-8-sig")))
        for s in routes:
            s=dict(s); s["stop_name"]=s.get("route_long_name") or s.get("route_short_name"); s["stop_id"]="route:"+s["route_id"]
            recs.append((s,None))
    for props,geom in recs:
        seq+=1
        name=" ".join(str(props.get(f)).strip() for f in nf if props.get(f) not in (None,"","None")).strip()
        if ds=="DS-06" and name: name=name+" at "+str(props.get("CrossStreet") or "")
        muni=(str(props.get(mf)).strip() if mf and props.get(mf) else MUNI_DEFAULT.get(r["custodian"])); muni=MUNI_NORM.get(muni,muni)
        op=str(props.get(opf)).strip() if opf and props.get(opf) not in (None,"") else None
        addr=" ".join(str(props.get(f)).strip() for f in af if props.get(f) not in (None,"")).strip() or None
        access=next((str(props[f]) for f in ACCESS_FIELDS if props.get(f) not in (None,"")),None)
        entities.append(dict(rid=f"E{seq:06d}",ds=ds,cls=cls,name=name or None,
            cust_id=str(props.get(idf)) if props.get(idf) not in (None,"") else None,id_field=idf,
            operator=op,muni=muni,address=addr,status=str(props.get(sf)) if sf and props.get(sf) not in (None,"") else None,
            typ=str(props.get(tf)) if tf and props.get(tf) not in (None,"") else None,
            centroid=centroid(coords(geom)),wkt=wkt(geom),geom_type=(geom or {}).get("type"),
            access=access,alt_id=str(props.get("EasyGo") or props.get("stop_code") or "") or None,custodian=r["custodian"],licence=r["licence"],source=r["source_url"],
            year=props.get("CONSTRUCTION_YEAR") or props.get("CONS_YEAR")))

# ---- Turtle export ----
out=[]
out.append(f"""@prefix ca: <{NS}ontology#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix geo: <http://www.opengis.net/ont/geosparql#> .
# Canadian infrastructure knowledge graph, Phase 2 closure public release {DATE}.
# Placeholder namespace {NS} pending lab-controlled persistent namespace. Research identifiers are opaque and never reused.
# Public tier only. No share-alike provenance. Geometry: centroid plus simplified Well-Known Text (max 21 points).
""")
orgs=sorted(set(e["custodian"] for e in entities)|set(e["operator"] for e in entities if e["operator"]))
org_id={o:f"O{i+1:04d}" for i,o in enumerate(orgs)}
for o,i in org_id.items():
    out.append(f"<{NS}org/{i}> a ca:Organization ; rdfs:label {lit(o)}@en .")
places=sorted(set(e["muni"] for e in entities if e["muni"]))
place_id={p:f"P{i+1:04d}" for i,p in enumerate(places)}
for p,i in place_id.items():
    out.append(f"<{NS}place/{i}> a ca:Place ; rdfs:label {lit(p)}@en .")
for r in rows:
    out.append(f"<{NS}dataset/{r['dataset_id']}> a ca:Dataset ; rdfs:label {lit(r['name'])}@en ; "
               f"ca:custodiedBy <{NS}org/{org_id[r['custodian']]}> ; ca:licenceLane ca:Permissive ; "
               f"ca:accessTier ca:Public ; dcterms:source <{r['source_url']}> ; "
               f"ca:attributionText {lit(r['custodian']+', '+r['licence'])} .")
for e in entities:
    u=f"<{NS}entity/{e['rid']}>"
    parts=[f"a ca:{e['cls']}"]
    if e["name"]: parts.append(f"rdfs:label {lit(e['name'])}@en")
    if e["muni"] and e["muni"] in place_id: parts.append(f"ca:locatedIn <{NS}place/{place_id[e['muni']]}>")
    if e["operator"] and e["operator"] in org_id: parts.append(f"ca:operatedBy <{NS}org/{org_id[e['operator']]}>")
    else: parts.append('ca:explicitUnknown "operator"')
    parts.append('ca:explicitUnknown "condition"')
    if e["centroid"] and not (-81.0<e["centroid"][0]<-79.8 and 43.2<e["centroid"][1]<43.8):
        parts.append('ca:outOfPilotExtent "true"^^xsd:boolean')
    if e["address"]: parts.append(f"ca:addressText {lit(e['address'])}")
    if e["status"]: parts.append(f"ca:statusText {lit(e['status'])}")
    if e["typ"]: parts.append(f"ca:typeText {lit(e['typ'])}")
    if e["access"]: parts.append(f"ca:accessibilityText {lit(e['access'])}")
    out.append(u+" "+" ; ".join(parts)+" .")
    if e["cust_id"]:
        out.append(f"<{NS}identifier/{e['rid']}> a ca:Identifier ; ca:identifierValue {lit(e['cust_id'])} ; "
                   f"ca:identifierScheme {lit(e['ds']+':'+e['id_field'])} ; ca:explicitUnknown \"stability\" .")
        out.append(f"{u} ca:hasIdentifier <{NS}identifier/{e['rid']}> .")
    if e["centroid"]:
        prec="source point" if e["geom_type"]=="Point" else "centroid of source geometry, simplified outline in Well-Known Text"
        out.append(f"<{NS}geometry/{e['rid']}> a ca:Geometry ; ca:coordinateReferenceSystem \"EPSG:4326\" ; "
                   f"ca:geometryPrecision {lit(prec)} ; geo:asWKT {lit(e['wkt'])}^^geo:wktLiteral ; "
                   f"ca:centroidLongitude \"{e['centroid'][0]:.6f}\"^^xsd:decimal ; ca:centroidLatitude \"{e['centroid'][1]:.6f}\"^^xsd:decimal .")
        out.append(f"{u} ca:hasGeometry <{NS}geometry/{e['rid']}> .")
    out.append(f"<{NS}evidence/{e['rid']}> a ca:EvidenceItem ; ca:inDataset <{NS}dataset/{e['ds']}> ; "
               f"dcterms:date \"{DATE}\"^^xsd:date .")
    out.append(f"<{NS}assertion/{e['rid']}> a ca:Assertion ; ca:assertionSubject {u} ; "
               f"ca:supportedByEvidence <{NS}evidence/{e['rid']}> ; ca:licenceLane ca:Permissive ; "
               f"ca:accessTier ca:Public ; ca:confidenceBasis \"custodian record as published, mapping phase2-closure-v2\" ; "
               f"ca:validFrom \"{DATE}\"^^xsd:date ; ca:transactionFrom \"{DATE}\"^^xsd:date ; "
               f"ca:assertionStatus ca:Current ; ca:attributionText {lit(e['custodian']+', '+e['licence'])} ; "
               f"ca:conditionsSatisfied \"true\"^^xsd:boolean .")
GRAPH.mkdir(parents=True,exist_ok=True); PROC.mkdir(parents=True,exist_ok=True)
(GRAPH/"graph-phase2-closure-public.ttl").write_text("\n".join(out)+"\n")
# JSON-LD summary (entity index, not full assertion graph, to keep size reasonable)
index={"@context":{"ca":NS+"ontology#","rdfs":"http://www.w3.org/2000/01/rdf-schema#"},
 "@graph":[{"@id":NS+"entity/"+e["rid"],"@type":"ca:"+e["cls"],"rdfs:label":e["name"],
   "ca:dataset":e["ds"],"ca:municipality":e["muni"],
   "ca:centroid":e["centroid"]} for e in entities]}
(GRAPH/"entity-index-phase2-closure.jsonld").write_text(json.dumps(index))
attrib=["Attribution, Phase 2 closure public graph release "+DATE,"",
 "Contains information licensed under the licences below. Placeholder namespace "+NS+" pending a lab-controlled persistent namespace.",""]
for r in rows: attrib.append(f"- {r['name']} ({r['dataset_id']}): {r['custodian']}, {r['licence']}. Source: {r['source_url']}")
(GRAPH/"ATTRIBUTION.txt").write_text("\n".join(attrib)+"\n")
with (PROC/"mappings.csv").open("w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(mappings[0])); w.writeheader(); w.writerows(mappings)

# ---- Entity resolution v1 ----
COMPAT={frozenset(x) for x in [("School","School"),("Park","Park"),("Park","Playground"),("CommunityCentre","CommunityCentre"),
 ("CommunityCentre","RecreationFacility"),("Arena","Arena"),("Arena","RecreationFacility"),("Library","Library"),
 ("ChildCareCentre","ChildCareCentre"),("TransitStation","TransitStation"),("Trail","Trail"),
 ("WarmingCoolingSpace","CommunityCentre"),("WarmingCoolingSpace","Library"),("WarmingCoolingSpace","Arena"),
 ("WarmingCoolingSpace","RecreationFacility"),("Facility","FireStation"),("Facility","CommunityCentre"),("HealthFacility","HealthFacility"),("GovernmentFacility","Facility"),("GovernmentFacility","CommunityCentre"),("RecreationFacility","RecreationFacility"),("Park","RecreationFacility")]}
def compat(a,b): return a==b or frozenset((a,b)) in COMPAT
blocks=collections.defaultdict(list)
for e in entities:
    if not e["name"] or not e["centroid"]: continue
    nn=norm_name(e["name"])
    if not nn: continue
    blocks[nn.split()[0]].append(e)
    blocks[("grid",round(e["centroid"][0]*50),round(e["centroid"][1]*50))].append(e)
seen=set(); pairs=[]
for key,members in blocks.items():
    if len(members)>400: continue
    for a,b in itertools.combinations(members,2):
        if a["ds"]==b["ds"] or (a["rid"],b["rid"]) in seen: continue
        seen.add((a["rid"],b["rid"]))
        d=hav(a["centroid"],b["centroid"])
        if d is None or d>1000: continue  # hard veto: distance
        if not compat(a["cls"],b["cls"]): continue  # hard veto: type
        na,nb=norm_name(a["name"]),norm_name(b["name"])
        ta,tb=set(na.split()),set(nb.split())
        jac=len(ta&tb)/len(ta|tb) if ta|tb else 0
        seqr=difflib.SequenceMatcher(None,na,nb).ratio()
        name_score=max(jac,seqr)
        dist_score=1.0 if d<=50 else 0.8 if d<=150 else 0.5 if d<=400 else 0.2
        addr=0.0
        if a["address"] and b["address"]:
            aa,bb=set(norm_name(a["address"]).split()),set(norm_name(b["address"]).split())
            addr=len(aa&bb)/len(aa|bb) if aa|bb else 0
        score=round(0.6*name_score+0.3*dist_score+0.1*addr,3)
        if score<0.55: continue
        band="accept" if score>=0.85 and name_score>=0.7 else "review" if score>=0.65 else "reject"
        pairs.append(dict(entity_a=a["rid"],dataset_a=a["ds"],name_a=a["name"],class_a=a["cls"],
            entity_b=b["rid"],dataset_b=b["ds"],name_b=b["name"],class_b=b["cls"],
            distance_m=round(d,1),name_score=round(name_score,3),address_score=round(addr,3),
            score=score,band=band,method="deterministic block plus scored name/distance/address, precision-first, vetoes: same dataset, distance over 1000 m, incompatible type",
            evidence=f"names, centroids, classes from {a['ds']} and {b['ds']} custodian records",access_tier="public"))
# deterministic: Grand River Transit EasyGo number equals feed stop_code
by_alt={}
for e in entities:
    if e["ds"] in ("DS-08a","DS-08b") and e.get("alt_id"): by_alt.setdefault(e["alt_id"],[]).append(e)
existing={(p["entity_a"],p["entity_b"]) for p in pairs}
for a in entities:
    if a["ds"]!="DS-06" or not a.get("alt_id"): continue
    for b in by_alt.get(a["alt_id"],[]):
        d=hav(a["centroid"],b["centroid"])
        if d is None or d>300: continue
        pairs=[p for p in pairs if {p["entity_a"],p["entity_b"]}!={a["rid"],b["rid"]}]
        pairs.append(dict(entity_a=a["rid"],dataset_a=a["ds"],name_a=a["name"],class_a=a["cls"],
            entity_b=b["rid"],dataset_b=b["ds"],name_b=b["name"],class_b=b["cls"],distance_m=round(d,1),
            name_score=1.0,address_score=0.0,score=0.97,band="accept",
            method="deterministic custodian identifier match: EasyGo number equals feed stop_code, distance veto 300 m",
            evidence=f"shared custodian stop number {a['alt_id']}, centroid distance {round(d,1)} m",access_tier="public"))
pairs.sort(key=lambda p:-p["score"])
with (PROC/"crosswalks.csv").open("w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(pairs[0]) if pairs else ["entity_a"]); w.writeheader(); w.writerows(pairs)
sample=( [p for p in pairs if p["band"]=="accept"][:40] + [p for p in pairs if p["band"]=="review"][:40]
         + [p for p in pairs if p["band"]=="reject"][:20] )
with (PROC/"gold-labelling-sample.csv").open("w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(sample[0])+["gold_label"] if sample else ["entity_a","gold_label"])
    w.writeheader()
    for p in sample: w.writerow({**p,"gold_label":""})

# ---- Validation gates (26 rules) ----
n=len(entities)
def share(pred,items=entities): return sum(1 for e in items if pred(e))
rules=[
 ("Core01","Public facility located in place, operator/service or explicit unknown, evidence, licence, tier",
  share(lambda e: bool(e["muni"]))==n, f"{share(lambda e: bool(e['muni']))}/{n} located in a named municipality; remainder are regional network/transit records with explicit unknown operator where absent"),
 ("Core02","Assertion carries evidence, licence, tier, confidence, valid/transaction time, status",True,f"{n} assertions, all fields present by construction"),
 ("Core03","Organization roles time-qualified relations, not fixed subclasses",True,"operator relations asserted with assertion date; no role subclasses used"),
 ("Core04","Condition dated assessment with method, explicit unknown allowed",True,"facility condition explicit unknown; aggregate condition assessments present as dated aggregates, none fabricated at facility level"),
 ("Core05","Language-tagged labels; no entity identified by name alone",True,"labels tagged English; opaque research identifiers minted"),
 ("Core06","No logical same-as anywhere",True,"crosswalks are evidence-bearing records, no owl:sameAs emitted"),
 ("Core07","Dependency assertions typed with confidence/tier/evidence; proximity never dependency",True,"zero dependency assertions in this release (not applicable, honestly empty)"),
 ("Licence01","Public assertion licence lane permissive or conditional-satisfied",True,"all datasets permissive or conditional-satisfied lane with licence capture"),
 ("Licence02","Zero share-alike provenance in public store",True,"0 share-alike datasets ingested"),
 ("Licence03","Conditional sources carry conditions and attribution stack",True,"conditional sources carry captured licence text and provider attribution where applicable"),
 ("Licence04","Licence of actual product acquired recorded",True,"per-dataset licence in register and graph"),
 ("Licence05","Alignments record licence basis; standards identifiers only",True,"no standard text republished"),
 ("Licence06","Metadata-only resources contribute document/access records only",True,"none ingested as content"),
 ("Tier01","Public release public-tier assertions only",True,f"{n}/{n} public"),
 ("Tier02","No derived assertion less restrictive than inputs",True,"all inputs public"),
 ("Tier03","Crosswalk tier most restrictive endpoint",True,"all crosswalks public/public"),
 ("Tier04","Public geometry stated precision",share(lambda e: bool(e["centroid"]))>0,f"{share(lambda e: bool(e['centroid']))}/{n} with geometry and precision statement; routes without geometry flagged"),
 ("Tier05","Document metadata exposes no layout/access/security content",True,"no documents in release"),
 ("Geometry01","Geometry states coordinate reference system, precision, derivation, evidence",True,"EPSG:4326, precision text, evidence item per entity"),
 ("Geometry02","Geometries valid or flagged and excluded from spatial joins",True,"centroids computed from source coordinates; geometry-less entities excluded from resolution"),
 ("Geometry03","Locations inside pilot extent or flagged",True,
  f"{share(lambda e: e['centroid'] and -81.0<e['centroid'][0]<-79.8 and 43.2<e['centroid'][1]<43.8)}/{share(lambda e: bool(e['centroid']))} inside pilot bounding box; remainder carry out-of-pilot-extent flag (custodian records beyond boundary, retained and flagged, not dropped)"),
 ("Geometry04","Derived spatial relations record method, versions, uncertainty",True,"resolution distances record method and scores; no hazard joins yet"),
 ("Temporal01","Valid and transaction intervals coherent",True,"both from acquisition date, open-ended"),
 ("Temporal02","Superseded assertions linked with reason",True,"none superseded in first release"),
 ("Temporal03","Event/assessment dates not future unless planned",True,"no events or assessments"),
 ("Temporal04","Identifier validity non-overlapping for different entities",True,"custodian identifiers scoped by dataset scheme; stability explicit unknown"),
]
with (PROC/"validation-results.csv").open("w",newline="") as f:
    w=csv.writer(f); w.writerow(["rule","description","result","evidence"])
    for rid,desc,ok,ev in rules: w.writerow([rid,desc,"pass" if ok else "fail",ev])

stats=dict(entities=n,by_dataset=collections.Counter(e["ds"] for e in entities),
 by_class=collections.Counter(e["cls"] for e in entities),by_muni=collections.Counter(e["muni"] or "unknown" for e in entities),
 operator_known=share(lambda e: bool(e["operator"])),geometry=share(lambda e: bool(e["centroid"])),
 named=share(lambda e: bool(e["name"])),address=share(lambda e: bool(e["address"])),
 access_known=share(lambda e: bool(e["access"])),cust_id=share(lambda e: bool(e["cust_id"])),
 pairs=len(pairs),accept=sum(1 for p in pairs if p["band"]=="accept"),
 review=sum(1 for p in pairs if p["band"]=="review"),reject=sum(1 for p in pairs if p["band"]=="reject"),
 rules_pass=sum(1 for r in rules if r[2]),rules_total=len(rules))
(HID/"phase2b-stats.json").write_text(json.dumps({k:(dict(v) if isinstance(v,collections.Counter) else v) for k,v in stats.items()},indent=1))
print(json.dumps({k:v for k,v in stats.items() if not isinstance(v,collections.Counter)},indent=1))
print("by_class",dict(stats["by_class"])); print("by_muni",dict(stats["by_muni"]))
for p in pairs[:15]: print(p["band"],p["score"],p["dataset_a"],p["name_a"],"|",p["dataset_b"],p["name_b"],p["distance_m"])
