# Jalal — Iowa Store Replenishment
Big Data Analytics project using actual Iowa Department of Revenue records, 2021–2025.

Start with documents/Iowa replenishment report.pdf and dashboard/Jalal dashboard.html.
The dashboard opens locally without installing Python. Keep figures/plotly.min.js in its relative folder.

## Folder guide
| Folder | Contents |
|---|---|
| data | Frozen 30,000-line sample, catalog lookup, prepared tables and dictionary |
| src | Sampling, preparation, Spark analysis, models, quality, streaming and ETL |
| notebooks | Three executed notebooks |
| sql | Warehouse, taxi and verified MySQL import queries |
| powerbi | Verified five-page PBIX and expanded eight-page editable project |
| dashboard | Tested interactive offline dashboard |
| figures | Analytical charts and Plotly runtime |
| results | Saved outputs, predictions, live cloud query results and HDFS logs |
| documents | Final report, poster, Jalal's slides, drawing, calculations and evidence PDFs |
| evidence | Browser captures, capture organizer and clearly separated templates |
| runtime | Isolated Hadoop/Spark lab configuration |
| recordings | Intentionally left for the student's recordings |

## Verified results
The full eligible population has 3,515,348 lines and $687,301,966.35 in gross sales.
The model sample has 30,000 lines, 367,803 bottles and $6,077,663.50 in sales.
The logistic model reached 78.12% test accuracy on 6,047 held-out lines.
HDFS streaming resumed with the same 827 closed groups and 65,357 bottles.
BigQuery and MySQL each reconciled 500 keys and $88,403.46.
BigQuery combined two 500-row sources into 1,000 records and 2,000 tags.
Ten taxi examples ran for January 2018. This month was selected for practice.
The private Google Sheet live formula updated from 500 to 501 rows after adding a real record.

Read STATUS.md for the remaining instructor and application checks. The drawing is digitally handwritten-style.
The screenshots document the actual offline dashboard and are labelled as browser captures.
They do not establish completion of full-desktop evidence requirements.
The expanded Power BI project remains to be verified in Desktop.
Public-comment API snapshots, live public Sheet publishing and associated Power BI refresh remain incomplete.
Recordings and GitHub actions were left out as requested.

See RUNNING.md for reproduction and CLOUD_LINKS.md for live files.
Source attribution and transformed-field definitions are in data/Dictionary.md.
Public data is credited to the Iowa Department of Revenue under CC BY 4.0.
AI assistance was used for code, analysis and document preparation.
