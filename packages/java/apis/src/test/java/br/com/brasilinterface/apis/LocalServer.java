package br.com.brasilinterface.apis;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * A loopback HTTP server for one test. Connection i runs script i; a connection past the scripts
 * just ends.
 */
final class LocalServer implements AutoCloseable {
  /** What a connection does once its request head has been read. */
  interface Script {
    void run(OutputStream out) throws IOException, InterruptedException;
  }

  private final ServerSocket server;
  private final List<Script> scripts;
  private final List<String> requestLines = new CopyOnWriteArrayList<>();
  private final AtomicInteger connections = new AtomicInteger();

  LocalServer(Script... scripts) throws IOException {
    this.server = new ServerSocket(0, 50, InetAddress.getLoopbackAddress());
    this.scripts = List.of(scripts);
    Thread thread = new Thread(this::serve);
    thread.setDaemon(true);
    thread.start();
  }

  /** The root URL of this server. */
  String url() {
    return "http://127.0.0.1:" + server.getLocalPort();
  }

  /** How many connections were accepted. */
  int connections() {
    return connections.get();
  }

  /** The request line of each connection, in order. */
  List<String> requestLines() {
    return requestLines;
  }

  /** A script that writes one raw reply. */
  static Script reply(String raw) {
    // Each connection ends after its reply, so the client must not keep it for another request.
    String closing = raw.replaceFirst("\r\n", "\r\nConnection: close\r\n");
    return out -> out.write(closing.getBytes(StandardCharsets.UTF_8));
  }

  /** A script that waits, then runs {@code then}. */
  static Script after(long millis, Script then) {
    return out -> {
      Thread.sleep(millis);
      then.run(out);
    };
  }

  @Override
  public void close() throws IOException {
    server.close();
  }

  private void serve() {
    while (true) {
      Socket client;
      try {
        client = server.accept();
      } catch (IOException e) {
        return;
      }
      try (client;
          BufferedReader in =
              new BufferedReader(
                  new InputStreamReader(client.getInputStream(), StandardCharsets.UTF_8))) {
        int index = connections.getAndIncrement();
        requestLines.add(String.valueOf(in.readLine()));
        String line;
        do {
          line = in.readLine();
        } while (line != null && !line.isEmpty());
        if (index < scripts.size()) {
          scripts.get(index).run(client.getOutputStream());
        }
      } catch (IOException | InterruptedException e) {
        // The client went away first; the next connection is served as usual.
        requestLines.add("failed: " + e);
      }
    }
  }
}
