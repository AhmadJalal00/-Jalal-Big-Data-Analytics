#!/bin/bash
# Only for the dedicated Docker lab. No host HDFS storage is used.
set -eu
test -f /.dockerenv && test "$(whoami)" = analyst || exit 2
mkdir -p "$HOME/conf" "$HOME/logs"
cp -n "$HADOOP_HOME"/etc/hadoop/*xml "$HOME/conf/"
cp -n "$HADOOP_HOME"/etc/hadoop/*sh "$HOME/conf/"
cp -n "$HADOOP_HOME"/etc/hadoop/*.properties "$HOME/conf/"
export HADOOP_LOG_DIR="$HOME/logs"
cat > "$HOME/conf/core-site.xml" <<'EOF'
<configuration>
 <property><name>fs.defaultFS</name><value>hdfs://127.0.0.1:9000</value></property>
</configuration>
EOF
cat > "$HOME/conf/hdfs-site.xml" <<'EOF'
<configuration>
 <property><name>dfs.replication</name><value>1</value></property>
 <property><name>dfs.namenode.name.dir</name><value>file:///home/analyst/name</value></property>
 <property><name>dfs.datanode.data.dir</name><value>file:///home/analyst/data</value></property>
 <property><name>dfs.namenode.http-address</name><value>127.0.0.1:9870</value></property>
 <property><name>dfs.permissions.enabled</name><value>true</value></property>
</configuration>
EOF
if [ ! -e "$HOME/name" ] && [ ! -e "$HOME/data" ]; then
  hdfs namenode -format -nonInteractive
fi
test -f "$HOME/name/current/VERSION"
for daemon in namenode datanode secondarynamenode; do
 pidfile="$HOME/logs/$daemon.pid"
 if [ ! -s "$pidfile" ] || ! kill -0 "$(cat "$pidfile")" 2>/dev/null; then
   nohup hdfs "$daemon" > "$HOME/logs/$daemon.log" 2>&1 </dev/null &
   echo "$!" > "$pidfile"
 fi
done
for attempt in {1..20}; do
  if timeout 12s hdfs dfsadmin -report 2>/dev/null | grep -q 'Live datanodes (1)'; then break; fi
  sleep 2
done
timeout 60s hdfs dfsadmin -safemode wait
hdfs dfsadmin -report | grep -q 'Live datanodes (1)' || exit 3
hdfs dfsadmin -report
whoami
hostname
java -version
hadoop version
cat "$HOME"/conf/{core,hdfs}-site.xml
ps -ef | grep -oE 'org.apache.hadoop.hdfs.server.[A-Za-z.]+(NameNode|DataNode)' || true
hdfs dfs -mkdir -p /user/analyst/iowa/input /user/analyst/iowa/private
hdfs dfs -put -f data/{orders,products,analysis}.csv /user/analyst/iowa/input/
hdfs dfs -ls /user/analyst/iowa/input
hdfs dfs -cat /user/analyst/iowa/input/orders.csv | head -3
hdfs dfs -get -f /user/analyst/iowa/input/orders.csv /tmp/returned.csv
cmp data/orders.csv /tmp/returned.csv && echo 'Round trip matches byte for byte'
hdfs dfs -du -h /user/analyst/iowa/input
hdfs fsck /user/analyst/iowa/input
hdfs dfs -chmod 700 /user/analyst/iowa/private
hdfs dfs -ls -d /user/analyst/iowa/private
if HADOOP_USER_NAME=guest hdfs dfs -ls /user/analyst/iowa/private; then echo 'Guest unexpectedly allowed'; exit 1; else echo 'Guest listing failed. Check for Permission denied above.'; fi
