
FROM quay.io/jupyter/pyspark-notebook:spark-4.2.1

RUN pip install --no-cache-dir confluent-kafka==2.6.0

RUN export PYTHONPATH="$SPARK_HOME/python:$(ls $SPARK_HOME/python/lib/py4j-*.zip)" && \
    python -c "from pyspark.sql import SparkSession; \
SparkSession.builder.master('local[1]').config('spark.jars.packages', \
'org.apache.spark:spark-sql-kafka-0-10_2.13:4.2.1').getOrCreate().stop()"


USER root
COPY start.sh /usr/local/bin/setup-data.sh
RUN sed -i 's/\r$//' /usr/local/bin/setup-data.sh && chmod 755 /usr/local/bin/setup-data.sh
USER ${NB_UID}

WORKDIR /home/jovyan/work
CMD ["setup-data.sh"]
