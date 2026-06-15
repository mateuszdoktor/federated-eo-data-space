# Federated EO Data Space for National Flood Monitoring

A lightweight metadata catalogue of Earth Observation resources supporting flood
monitoring and early warning activities. The system organises resources from multiple
independent providers into a single discoverable catalogue exposed through a REST API.

This project was developed as part of the course
*Data Spaces and Federated Data Engineering for Orbital and Space Observations*
at AGH University of Krakow (2026).

---

## Table of Contents

1. [Project Objective](#1-project-objective)
2. [EO Resource Investigation](#2-eo-resource-investigation)
3. [Resource Selection and Justification](#3-resource-selection-and-justification)
4. [Federated Data Space Design](#4-federated-data-space-design)
5. [Implementation](#5-implementation)
6. [Setup and Running](#6-setup-and-running)
7. [API Reference](#7-api-reference)
8. [Example curl Commands](#8-example-curl-commands)

---

## 1. Project Objective

The goal is to investigate EO resources relevant to flood monitoring, select those
suitable for operational use, and organise them into a simple Federated EO Data Space
that supports resource discovery, comparison and recommendation.

The proposed service must support the following operational requirements:

| ID | Requirement |
|----|-------------|
| `flood_detection` | Detecting the onset and location of flooding |
| `flood_extent_assessment` | Mapping the spatial extent of flooded areas |
| `cloudy_conditions` | Operating under overcast or rainy skies |
| `night_operations` | Continuous monitoring including night-time |
| `emergency_response` | Supporting rapid crisis response activities |

---

## 2. EO Resource Investigation

The following resources were investigated for their potential to support the operational
requirements above. Each was evaluated on: sensor type, spatial resolution, revisit
frequency, access model, and relevance to flood monitoring.

### Sentinel-1

Sentinel-1 is a C-band Synthetic Aperture Radar (SAR) satellite operated by ESA as part
of the Copernicus programme. SAR sensors actively emit microwave pulses and measure
backscatter, making them completely independent of sunlight and cloud cover.

For flood monitoring, SAR is the primary remote sensing technology. Open water produces
very low backscatter (dark signatures on SAR images), making flooded areas easy to detect
even when thick cloud cover prevents optical imaging. Sentinel-1 operates in multiple
acquisition modes: Interferometric Wide swath (IW), Extra Wide swath (EW) and Strip Map
(SM), producing Ground Range Detected (GRD), Single Look Complex (SLC) and Ocean (OCN)
products. The 10 m spatial resolution and 6-day revisit cycle (with both satellites) make
it well suited to operational flood monitoring.

**Conclusion:** Essential. The only resource that fulfils cloudy-conditions and
night-operations requirements for surface-level flood detection.

### Sentinel-2

Sentinel-2 is a multispectral optical satellite providing 13 spectral bands at 10–60 m
resolution with a 5-day revisit cycle. It is operated in tandem (Sentinel-2A and 2B) and
produces Level-1C (top-of-atmosphere) and Level-2A (bottom-of-atmosphere) products.

During cloud-free conditions, Sentinel-2 provides excellent flood extent mapping using
the Short Wave Infrared (SWIR) bands, which are sensitive to water content and allow clear
delineation of inundated areas at high spatial detail. It is complementary to Sentinel-1:
where SAR detects flooding regardless of cloud cover, optical imagery provides more
intuitive and spectrally rich visualisation when conditions permit.

**Conclusion:** Selected. High value for post-event assessment and cloud-free flood extent
mapping. Important complement to Sentinel-1.

### Sentinel-3

Sentinel-3 carries two main instruments: OLCI (Ocean and Land Colour Instrument, 300 m
resolution) and SLSTR (Sea and Land Surface Temperature Radiometer). Its primary missions
are ocean monitoring and sea surface temperature, though it also produces land products.
With a 2-day revisit cycle and 1270 km swath, it provides frequent wide-area coverage.

The 300 m spatial resolution is too coarse for detailed local flood mapping — a typical
urban flood event at that scale involves only a handful of pixels. However, it was
investigated because it was listed as a candidate resource and does offer value for
large-scale, continental-level flood extent assessment.

**Conclusion:** Included with noted limitations. Not suitable as a primary flood
monitoring tool due to low resolution, but retained to demonstrate the range of
Copernicus assets and because it has niche utility for wide-area overviews.

### Sentinel-5P

Sentinel-5P carries the TROPOMI instrument measuring atmospheric trace gases: NO₂, O₃,
SO₂, CO, CH₄ and aerosols at approximately 3.5 × 5.5 km resolution. Its mission is
atmospheric composition monitoring, not surface observation.

It was investigated but determined to be outside the scope of this project. Flood
monitoring requires surface observations (water bodies, land cover). Atmospheric products
from Sentinel-5P do not contribute to the five operational requirements defined for the
flood monitoring service.

**Conclusion:** Investigated, not selected. No direct relevance to surface flood
detection or extent assessment.

### Copernicus EMS (Emergency Management Service)

Copernicus EMS is operated by the European Commission / JRC and provides two main
services relevant to flood monitoring: the **Rapid Mapping** component activates within
hours of a flood event and delivers georeferenced delineation maps of affected areas;
the **European Flood Awareness System (EFAS)** provides advance flood warnings across
Europe up to 10 days ahead.

EMS does not provide continuous raw satellite imagery — it is an on-demand service
activated by authorised users (national civil protection agencies). When activated, it
sources imagery from multiple satellites (including Sentinel-1, Sentinel-2 and commercial
providers) and produces ready-to-use GIS products.

**Conclusion:** Selected. The authoritative operational product for flood emergency
response. The on-demand nature is a known limitation but does not reduce its value as a
resource in the Data Space.

### Copernicus Land Monitoring Service (CLMS)

CLMS is managed by the European Environment Agency and provides pan-European reference
datasets: CORINE Land Cover, Urban Atlas, High Resolution Layers (imperviousness, tree
cover, water bodies) and a pan-European Digital Elevation Model (EU-DEM).

CLMS data is not a real-time monitoring service but provides essential background
information: land cover determines runoff characteristics; elevation data defines
catchment areas and flood paths; impervious surface maps help model urban flooding. This
data feeds into flood risk modelling and is used as reference context in flood extent
assessment.

**Conclusion:** Selected. Provides indispensable reference datasets for flood risk
analysis and interpretation of active monitoring data.

### EUMETSAT Meteosat / MSG

The Meteosat Second Generation (MSG) satellites carry the SEVIRI instrument, a
multi-spectral imager with a 15-minute repeat cycle over Europe and Africa from
geostationary orbit. Despite the coarse 3 km spatial resolution, the very high temporal
frequency makes MSG particularly valuable for flood *early warning*: tracking the
development of precipitation systems, monitoring cloud formation over catchment areas and
estimating rainfall intensity using infrared channels.

MSG data requires registration at the EUMETSAT Earth Observation Portal
(eoportal.eumetsat.int), distinguishing it from the freely accessible Copernicus datasets.

**Conclusion:** Selected. The high temporal frequency fills a gap not covered by any
Sentinel mission: continuous near-real-time meteorological context for flood early
warning. Complements the surface observation capabilities of the Sentinel satellites.

### Copernicus Data Space Ecosystem (CDSE)

CDSE is not a satellite sensor but the unified data access platform for all Copernicus
Sentinel missions. It provides free, open access to the full archive of Sentinel-1, -2,
-3 and -5P data through OData and STAC APIs, as well as a browser-based data explorer
and cloud processing capabilities.

Including CDSE as a resource in the Data Space is justified because it is itself a
*federation node* that aggregates data from multiple missions under one access point. For
any user or system building on Copernicus data, CDSE is the primary operational entry
point.

**Conclusion:** Selected as a platform resource. Represents the access gateway and
demonstrates the federated nature of the data space — a single endpoint providing access
to multiple missions from multiple satellites.

---

## 3. Resource Selection and Justification

Seven resources were selected for inclusion in the Federated EO Data Space:

| Resource | Provider | Node | Key reason for selection |
|---|---|---|---|
| Sentinel-1 | ESA / Copernicus | copernicus-dataspace | All-weather SAR — primary flood sensor |
| Sentinel-2 | ESA / Copernicus | copernicus-dataspace | High-res optical — cloud-free flood extent |
| Sentinel-3 | ESA / Copernicus | copernicus-dataspace | Wide-area context, frequent revisit |
| Copernicus EMS | European Commission / JRC | copernicus-ems-node | Authoritative rapid mapping for emergencies |
| CLMS | European Environment Agency | clms-node | Reference land cover and elevation data |
| EUMETSAT Meteosat / MSG | EUMETSAT | eumetsat-node | 15-min repeat cycle — precipitation / early warning |
| Copernicus Data Space Ecosystem | ESA / Copernicus | copernicus-dataspace | Unified access gateway for Sentinel missions |

### Operational Requirements Coverage Matrix

| Requirement | Sentinel-1 | Sentinel-2 | Sentinel-3 | EMS | CLMS | EUMETSAT | CDSE |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| flood_detection | ✓ | ✓ | | ✓ | | | ✓ |
| flood_extent_assessment | ✓ | ✓ | ✓ | ✓ | ✓ | | ✓ |
| cloudy_conditions | ✓ | | | | | ✓ | ✓ |
| night_operations | ✓ | | | | | ✓ | ✓ |
| emergency_response | | | | ✓ | ✓ | ✓ | ✓ |

Key observations:
- **Sentinel-1** is the only resource supporting all-weather and night-time flood detection simultaneously.
- **Copernicus EMS** and **CDSE** are the most broadly capable across requirements.
- **EUMETSAT MSG** uniquely covers cloudy-conditions and night-operations from a meteorological perspective (precipitation monitoring, not surface imaging).
- **CLMS** provides the reference context needed to interpret results from all active sensors.
- No single resource covers all five requirements — operational use requires combining resources, which is precisely what a federated data space enables.

---

## 4. Federated Data Space Design

### Federation Node Concept

A **federation node** represents the infrastructure of an original data provider. Each
EO resource belongs to exactly one node, which records where the data originates and
how it can be accessed. This design mirrors real federated data space architectures where
a central catalogue aggregates metadata from distributed, independent provider nodes
without centralising the actual data.

Four nodes are defined in this system:

| Node ID | Provider | Base URL |
|---|---|---|
| `copernicus-dataspace` | ESA / Copernicus | https://dataspace.copernicus.eu |
| `eumetsat-node` | EUMETSAT | https://data.eumetsat.int |
| `copernicus-ems-node` | European Commission / JRC | https://emergency.copernicus.eu |
| `clms-node` | European Environment Agency | https://land.copernicus.eu |

### Data Sources

Resource metadata is loaded at startup through a two-tier approach:

1. **Live STAC fetch (Copernicus Data Space):** Sentinel-1, -2 and -3 metadata is
   fetched directly from the Copernicus STAC catalog
   (`catalogue.dataspace.copernicus.eu/stac/collections`). This returns authoritative
   descriptions and temporal coverage directly from ESA. If the catalog is unreachable,
   the system falls back transparently to the curated seed data.

2. **Curated enrichment data (all providers):** Fields that no provider API exposes —
   `operational_requirements`, `strengths`, `limitations` — are defined in
   `enrichment/*.json` overlay files. These are merged with any live data retrieved. For
   providers without a usable programmatic API (EUMETSAT, EMS, CLMS), the enrichment
   file is the sole data source.

This hybrid approach keeps the catalogue grounded in real provider APIs where possible
while maintaining a stable, domain-enriched schema regardless of network availability.

---

## 5. Implementation

### Technology stack

| Component | Technology |
|---|---|
| API framework | FastAPI (Python 3.11+) |
| Database | DuckDB (embedded, single file) |
| HTTP client | httpx (CDSE STAC fetch) |
| Schema validation | Pydantic v2 |
| Server | Uvicorn |

### Project structure

```
federated-eo-dataspace/
├── main.py                  — FastAPI application, all route handlers
├── database.py              — DuckDB connection, schema, seed, upsert
├── models.py                — Pydantic response schemas
├── fetchers/
│   ├── base.py              — BaseFetcher interface and FetchResult dataclass
│   ├── cdse.py              — Live CDSE STAC fetch with enrichment overlay
│   ├── eumetsat.py          — Enrichment-only (EUMETSAT requires registration)
│   ├── ems.py               — Enrichment-only (no collection metadata API)
│   ├── clms.py              — Enrichment-only (no standardised catalog API)
│   └── __init__.py          — run_all_fetchers() orchestrator
├── enrichment/
│   ├── cdse.json            — Domain overlay for CDSE STAC collections
│   ├── eumetsat.json        — Full metadata for EUMETSAT MSG
│   ├── ems.json             — Full metadata for Copernicus EMS
│   └── clms.json            — Full metadata for CLMS
├── seed/
│   └── resources.json       — Fallback data if fetchers and DB are empty
├── requirements.txt
└── README.md
```

### Startup behaviour

```
Application start
    │
    ├── init_db()           Create resources table; seed from JSON if empty
    │
    └── run_all_fetchers()  CdseFetcher  → STAC API → merge enrichment → upsert
                            EumetSatFetcher → enrichment/eumetsat.json → upsert
                            EmsFetcher      → enrichment/ems.json      → upsert
                            ClmsFetcher     → enrichment/clms.json     → upsert
```

---

## 6. Setup and Running

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

The database file `dataspace.duckdb` is created automatically. It is excluded from
version control (`.gitignore`).

Interactive API documentation (Swagger UI): **http://localhost:8000/docs**

---

## 7. API Reference

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Health check — API status and resource count |
| `GET` | `/resources` | List all resources with optional filters |
| `GET` | `/resources/{id}` | Get a single resource by ID |
| `GET` | `/providers` | List all federation nodes with their resources |
| `GET` | `/search` | Free-text search across name, description, strengths, limitations, products |
| `GET` | `/compare` | Side-by-side comparison of 2–4 resources with a capability matrix |
| `GET` | `/recommend` | Rank resources by coverage of requested operational requirements |
| `GET` | `/requirements` | List all operational requirement IDs with supporting resources |

### Filter parameters for `GET /resources`

| Parameter | Example | Description |
|---|---|---|
| `provider` | `?provider=ESA` | Partial, case-insensitive match on provider name |
| `requirement` | `?requirement=cloudy_conditions` | Resources supporting this requirement |
| `sensor_type` | `?sensor_type=SAR` | Partial match on sensor type |
| `federation_node` | `?federation_node=eumetsat-node` | Exact match on node ID |
| `access_type` | `?access_type=open` | Exact match (`open` or `registration`) |

### Resource IDs

| ID | Resource |
|----|----------|
| `sentinel-1` | Sentinel-1 |
| `sentinel-2` | Sentinel-2 |
| `sentinel-3` | Sentinel-3 |
| `copernicus-ems` | Copernicus EMS |
| `clms` | Copernicus Land Monitoring Service |
| `eumetsat-msg` | EUMETSAT Meteosat / MSG |
| `copernicus-dataspace-ecosystem` | Copernicus Data Space Ecosystem |

---

## 8. Example curl Commands

```bash
# Health check
curl http://localhost:8000/health

# All 7 resources
curl http://localhost:8000/resources

# Resources supporting flood detection in cloudy conditions
curl "http://localhost:8000/resources?requirement=cloudy_conditions"

# Only SAR sensors
curl "http://localhost:8000/resources?sensor_type=SAR"

# Only open-access resources
curl "http://localhost:8000/resources?access_type=open"

# Resources from the EUMETSAT node
curl "http://localhost:8000/resources?federation_node=eumetsat-node"

# Single resource detail
curl http://localhost:8000/resources/sentinel-1

# All federation nodes with their resources
curl http://localhost:8000/providers

# Free-text search
curl "http://localhost:8000/search?q=SAR"
curl "http://localhost:8000/search?q=precipitation"
curl "http://localhost:8000/search?q=flood"

# Recommend resources for a night-time flood event under cloud cover
curl "http://localhost:8000/recommend?requirements=cloudy_conditions,night_operations"

# Recommend resources for a full emergency response scenario
curl "http://localhost:8000/recommend?requirements=flood_detection,flood_extent_assessment,emergency_response"

# Compare SAR vs optical
curl "http://localhost:8000/compare?ids=sentinel-1,sentinel-2"

# Compare three resources
curl "http://localhost:8000/compare?ids=sentinel-1,sentinel-2,copernicus-ems"

# List all requirement identifiers with supporting resource counts
curl http://localhost:8000/requirements
```
