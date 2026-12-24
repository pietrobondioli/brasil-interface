package br.com.brasilinterface.apis;

import java.io.ByteArrayOutputStream;
import java.net.http.HttpResponse;
import java.nio.ByteBuffer;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.Flow;
import org.jspecify.annotations.Nullable;

/**
 * The body of a reply: a 2xx or 404 body is read up to 32 MiB, any other body is dropped (DEC-340).
 */
final class ReplyBody {
  // Up to this size of a 2xx or 404 body, after any gzip the HTTP library undoes (DEC-340).
  static final int MAX = 32 * 1024 * 1024;

  private ReplyBody() {}

  /**
   * The body handler: a 2xx or 404 body is kept up to the limit; any other body is dropped before
   * it is read, so a body that never ends cannot hold the reply (DEC-340).
   */
  static HttpResponse.BodySubscriber<byte[]> handlerFor(HttpResponse.ResponseInfo info) {
    return new CappedBody(readsBody(info.statusCode()) ? MAX : 0);
  }

  /**
   * Whether the body of a reply with this status is read: a 2xx, and a 404 that can carry the
   * reason.
   */
  static boolean readsBody(int status) {
    return status / 100 == 2 || status == 404;
  }

  /** The bytes as a buffer, or null when they are over the limit (DEC-340). */
  static @Nullable ByteBuffer wrapped(byte @Nullable [] bytes) {
    return bytes == null ? null : ByteBuffer.wrap(bytes);
  }

  /**
   * Collects a body up to {@code limit} bytes. It completes with null when the body is over it. A
   * limit of 0 drops the body unread: it is cancelled before any byte is taken, and completes
   * empty.
   */
  private static final class CappedBody implements HttpResponse.BodySubscriber<byte[]> {
    private final int limit;
    private final CompletableFuture<byte[]> body = new CompletableFuture<>();
    private final ByteArrayOutputStream bytes = new ByteArrayOutputStream();
    private final CompletableFuture<Flow.Subscription> subscription = new CompletableFuture<>();

    CappedBody(int limit) {
      this.limit = limit;
    }

    @Override
    public void onSubscribe(Flow.Subscription value) {
      subscription.complete(value);
      if (limit == 0) {
        value.cancel();
        body.complete(new byte[0]);
      } else {
        value.request(Long.MAX_VALUE);
      }
    }

    @Override
    public void onNext(List<ByteBuffer> buffers) {
      for (ByteBuffer buffer : buffers) {
        byte[] chunk = new byte[buffer.remaining()];
        buffer.get(chunk);
        bytes.write(chunk, 0, chunk.length);
      }
      if (bytes.size() > limit) {
        subscription.join().cancel();
        body.complete(null);
      }
    }

    @Override
    public void onError(Throwable error) {
      body.completeExceptionally(error);
    }

    @Override
    public void onComplete() {
      body.complete(bytes.toByteArray());
    }

    @Override
    public CompletionStage<byte[]> getBody() {
      return body;
    }
  }
}
