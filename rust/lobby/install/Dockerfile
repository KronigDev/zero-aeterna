# The program is complete in itself, so that the image needs nothing else.
FROM scratch
COPY zero-aeterna-lobby /zero-aeterna-lobby
ENV LOBBY_DATA=/data
VOLUME /data
EXPOSE 20597/tcp 20597/udp
STOPSIGNAL SIGTERM
ENTRYPOINT ["/zero-aeterna-lobby"]
