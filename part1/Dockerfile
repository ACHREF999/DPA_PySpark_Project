# pinned base image: same Spark version (4.2.1) the notebook outputs were produced with
# see https://quay.io/repository/jupyter/pyspark-notebook?tab=tags
FROM quay.io/jupyter/pyspark-notebook:spark-4.2.1

# curl and unzip (needed by download.sh) are already part of the base image
USER root
COPY start-with-data.sh /usr/local/bin/start-with-data.sh
RUN sed -i 's/\r$//' /usr/local/bin/start-with-data.sh \
    && chmod 755 /usr/local/bin/start-with-data.sh

USER ${NB_UID}

# remove pre-existing work directory
RUN rm -rf /home/jovyan/work

# copies the project folder with the correct permissions to the working
# directory of the container/notebook (local data/ is excluded via .dockerignore)
COPY --chown=1000:100 project /home/jovyan

# data/ is the mount point of the data volume; creating it here as jovyan
# makes the volume writable by the notebook user
RUN sed -i 's/\r$//' /home/jovyan/download.sh \
    && mkdir -p /home/jovyan/data

# downloads the data on first start, then launches Jupyter
CMD ["start-with-data.sh"]
