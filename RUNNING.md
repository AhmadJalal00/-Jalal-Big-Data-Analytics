# Reproducing the analysis

Open a terminal in this project folder. Keep the original results folder as the execution record. Use a separate copy of the project for reruns because the scripts replace their named outputs.

Install Python 3.10 or newer and the packages in requirements.txt in a virtual environment. The Spark run used Python 3.10, Java 11 and PySpark 3.5.7 in Ubuntu 22.04. The notebooks include executed results and can also be read without starting Spark.

Run the local preparation and warehouse rehearsal with the following commands.

```text
python src/prepare.py
python src/etl.py
python src/charts.py
```

For an independent Spark run, runtime/replay.sh creates a fresh container, copies the sample, starts Hadoop and runs exploration, models, quality checks, streaming and both prediction function tests. Run it from Linux with Docker available, supplying an Apache Hadoop 3.4.1 binary archive. The script verifies the archive checksum and writes results under replays. It leaves its container stopped for inspection. The helper has been corrected after the recorded startup issue. The complete revised wrapper has not yet been rerun.

```text
bash runtime/replay.sh /absolute/path/to/hadoop-3.4.1.tar.gz
```

To reconstruct the sample from the publisher, run src/sample.py with the two ZIP archives as positional arguments, or with no arguments to download current exports. An updated source can change the sample. results/source_manifest.json records checksums, retrieval time and sampling method for this delivery. The full sales export is large, so allow several gigabytes of free disk space.

Open powerbi/Iowa.pbix in Power BI Desktop. Its two embedded tables contain 30,000 sample rows and 60 monthly population aggregates. The editable project is Iowa.pbip. The PBIP may need a refresh after cloning because local data caches are excluded. Historical-cost visuals cover only rows with recorded costs. The catalog-cost page is a later-price scenario.

The cloud mode in src/etl.py requires authenticated Google application credentials and BDA_PROJECT, BDA_TRANSACTIONS, BDA_SHEET_A and BDA_SHEET_B environment variables. Sheet variables contain private sheet IDs. Optional variables with the suffix _TAB select a tab. Default tab name is Sheet1. Running --cloud replaces named tables in sales_dw and survey, so use a dedicated project. Cloud runs were not performed for this delivery.

The public-comments script requires YOUTUBE_API_KEY and YOUTUBE_CHANNEL_ID through private environment settings. Its snapshots are excluded from Git. No real comment snapshot is included. Review the comments for personal information before sharing any output.

Use src/apps.py forest or src/apps.py logistic within an environment that can reach the saved Spark models. The apps bind to localhost only. The --test argument checks valid and invalid inputs without starting a Gradio server. Both function tests passed in the recorded lab. Browser interaction with the Gradio forms remains to be demonstrated.

The recorded lab container is iowa-study-1231. It was stopped after execution to release memory. Source archives and intermediate files remain in the parent work folder. They are outside the delivery folder.


Live results were subsequently verified through the connected BigQuery tools and an isolated MySQL 8.4 container. See CLOUD_LINKS.md and the results files. The Python cloud adapter itself was not authenticated in this run. Run python src/dashboard.py from the repository root to regenerate the offline dashboard.
