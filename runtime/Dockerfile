FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64 PYSPARK_PYTHON=/usr/bin/python3 PYSPARK_DRIVER_PYTHON=/usr/bin/python3 SPARK_LOCAL_IP=127.0.0.1
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-11-jre-headless python3 python3-pip procps curl ca-certificates libgomp1 && rm -rf /var/lib/apt/lists/*
RUN python3 -m pip install --no-cache-dir --timeout 180 pyspark==3.5.7 numpy==1.26.4 pandas==2.2.3 pyarrow==17.0.0
RUN useradd -m analyst
ENV HADOOP_HOME=/opt/hadoop HADOOP_CONF_DIR=/home/analyst/conf PATH=/opt/hadoop/bin:/opt/hadoop/sbin:$PATH
WORKDIR /project
USER analyst
CMD ["sleep","infinity"]
