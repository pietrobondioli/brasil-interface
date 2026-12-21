# frozen_string_literal: true

require "brasil_interface/apis"

module ApisSupport
  Http = BrasilInterface::Apis::Http

  # The transport a test can replace: `answer` is a proc of (client, path), or nil for the real request.
  module Transport
    class << self
      attr_accessor :answer
    end

    def send_request(client, path)
      Transport.answer ? Transport.answer.call(client, path) : super
    end
  end
  Http.singleton_class.prepend(Transport)

  # Answers every request of the block with `reply` (a Reply, or a proc giving one) and yields the requests made,
  # as "base path" strings. The real transport is back afterwards.
  def with_reply(reply)
    requests = []
    Transport.answer = lambda { |client, path|
      requests << "#{client.base_url}#{path}"
      reply.is_a?(Proc) ? reply.call : reply
    }
    yield requests
  ensure
    Transport.answer = nil
  end

  def ok(text)
    Http::Reply.new(status: 200, retry_after: nil, text:)
  end
end
