#!/usr/bin/env bash
# Run in a fresh Linux Docker lab from the repository root. All input is copied.
set -euo pipefail
archive=$(realpath "$1")
echo "09cda6943625bc8e4307deca7a4df76d676a51aca1b9a0171938b793521dfe1ab5970fdb9a490bab34c12a2230ffdaed2992bad16458169ac51b281be1ab6741  $archive" | sha512sum --check -
lab="iowa-lab-$(date +%s)"
out="$PWD/replays/$lab"
mkdir -p "$out"
docker build -t iowa-lab:spark357 runtime
docker run -d --name "$lab" --hostname iowa-lab --add-host iowa-lab:127.0.0.1 --network none --memory 5200m --cpus 4 \
 --mount "type=bind,source=$archive,target=/tmp/hadoop.tar.gz,readonly" iowa-lab:spark357
trap 'docker stop "$lab" >/dev/null' EXIT
docker cp src "$lab:/project/"
docker cp data "$lab:/project/"
docker cp runtime "$lab:/project/"
docker exec -u root "$lab" bash -ec 'mkdir -p /opt/hadoop/logs /project/results/logs
tar -xzf /tmp/hadoop.tar.gz --strip-components=1 -C /opt/hadoop
chown -R analyst:analyst /project /opt/hadoop/logs'
run_job() {
  local log=$1
  shift
  docker exec "$lab" "$@" 2>&1 | tee "$out/$log.txt"
}
run_job hdfs bash runtime/start.sh
for job in explore models quality stream; do run_job "$job" python3 "src/$job.py"; done
for model in forest logistic; do run_job "app-$model" python3 src/apps.py "$model" --test; done
run_job final_fsck hdfs fsck /user/analyst/iowa
run_job hdfs_listing hdfs dfs -ls -R /user/analyst/iowa
docker cp "$lab:/project/results" "$out/"
echo "Results saved to $out. The isolated container $lab will be stopped and kept for inspection."
