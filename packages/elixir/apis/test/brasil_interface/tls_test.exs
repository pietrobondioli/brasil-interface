defmodule BrasilInterface.Apis.TlsTest do
  # The certificates of a local TLS server (C-NET-2). The one trusted authority is loaded as the trust
  # store (public_key:cacerts_load/1), so no test depends on the operating system's CAs. Not async: the
  # trust store is global. Keys and certificates are made here, so none is in the repository.
  use ExUnit.Case, async: false

  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.Transport

  @moduletag :capture_log

  @sha256_rsa {1, 2, 840, 113_549, 1, 1, 11}
  @rsa {1, 2, 840, 113_549, 1, 1, 1}
  @common_name {2, 5, 4, 3}
  @san {2, 5, 29, 17}
  @basic_constraints {2, 5, 29, 19}
  @authority "brasil-interface test CA"
  @valid {~c"250101000000Z", ~c"350101000000Z"}
  @expired {~c"200101000000Z", ~c"210101000000Z"}

  setup do
    ca = authority()
    {ca_der, _ca_key} = ca

    path =
      Path.join(
        System.tmp_dir!(),
        "brasil-interface-trust-#{System.unique_integer([:positive])}.pem"
      )

    File.write!(path, :public_key.pem_encode([{:Certificate, ca_der, :not_encrypted}]))
    :ok = :public_key.cacerts_load(path)

    on_exit(fn ->
      :public_key.cacerts_clear()
      File.rm(path)
    end)

    {:ok, trusted: issue("localhost", ca), ca: ca}
  end

  test "a certificate the trust store holds, for the host name in the URL, is read", %{
    trusted: trusted
  } do
    port = tls_server(trusted)

    client = client(port, "localhost")
    assert {:ok, %{status: 200, text: "[]"}} = Transport.request(client, "/x")
  end

  test "a URL host name the certificate does not name is network (C-NET-2)", %{trusted: trusted} do
    # The certificate names localhost only: the IP literal 127.0.0.1 is not in it.
    port = tls_server(trusted)

    client = client(port, "127.0.0.1")
    assert {:error, %{kind: :network}} = Transport.request(client, "/x")
  end

  test "a certificate that the trust store does not hold is network" do
    port = tls_server(issue("localhost", authority()))

    client = client(port, "localhost")
    assert {:error, %{kind: :network}} = Transport.request(client, "/x")
  end

  test "a certificate past its end date is network, even from the trusted authority", %{ca: ca} do
    port = tls_server(issue("localhost", ca, @expired))

    client = client(port, "localhost")
    assert {:error, %{kind: :network}} = Transport.request(client, "/x")
  end

  test "no trusted store is network, and no socket is opened (C-ERR-2)" do
    :public_key.cacerts_clear()
    Application.put_env(:public_key, :cacerts_path, "/nonexistent/brasil-interface-ca.pem")
    on_exit(fn -> Application.delete_env(:public_key, :cacerts_path) end)

    {:ok, listen} = :gen_tcp.listen(0, [:binary, active: false, ip: {127, 0, 0, 1}])
    {:ok, port} = :inet.port(listen)

    client = client(port, "localhost")
    assert {:error, %{kind: :network}} = Transport.request(client, "/x")
    assert {:error, :timeout} = :gen_tcp.accept(listen, 200)
    :gen_tcp.close(listen)
  end

  test "a TLS handshake that does not finish by the deadline is timeout" do
    port = stalled_handshake_server(self())

    client = client(port, "localhost", 300)
    assert {:error, %{kind: :timeout}} = Transport.request(client, "/x")

    assert_receive :stalled, 5_000
  end

  defp client(port, host, timeout \\ 5_000) do
    {:ok, client} = Http.client("ibge.listStates", "https://#{host}:#{port}", timeout: timeout)
    client
  end

  # A TLS server that answers the first connection with an empty JSON list, then closes. Gives its port.
  defp tls_server({der, key}) do
    {:ok, listen} =
      :ssl.listen(0,
        cert: der,
        key: {:RSAPrivateKey, :public_key.der_encode(:RSAPrivateKey, key)},
        reuseaddr: true,
        active: false,
        ip: {127, 0, 0, 1}
      )

    {:ok, {_ip, port}} = :ssl.sockname(listen)
    spawn(fn -> answer(listen) end)
    port
  end

  defp answer(listen) do
    {:ok, transport} = :ssl.transport_accept(listen)

    case :ssl.handshake(transport, 5_000) do
      {:ok, socket} ->
        {:ok, _request} = :ssl.recv(socket, 0, 5_000)

        :ok =
          :ssl.send(
            socket,
            "HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\n[]"
          )

        :ssl.close(socket)

      {:error, _reason} ->
        :ok
    end
  end

  # A TCP server that accepts, then never answers the TLS handshake. It reports :stalled once the
  # client has closed the connection, which is at the deadline.
  defp stalled_handshake_server(parent) do
    {:ok, socket} =
      :gen_tcp.listen(0, [:binary, active: false, reuseaddr: true, ip: {127, 0, 0, 1}])

    {:ok, {_ip, port}} = :inet.sockname(socket)

    spawn(fn ->
      {:ok, conn} = :gen_tcp.accept(socket)
      drain(conn)
      send(parent, :stalled)
    end)

    port
  end

  # Reads until the client closes the connection.
  defp drain(conn) do
    case :gen_tcp.recv(conn, 0, 5_000) do
      {:ok, _bytes} -> drain(conn)
      {:error, _reason} -> :ok
    end
  end

  # The authority: a self-signed CA certificate. Gives its DER and its private key.
  defp authority do
    key = gen_key()

    {certificate(@authority, key, @authority, key, @valid, [
       {:Extension, @basic_constraints, true, {:BasicConstraints, true, :asn1_NOVALUE}}
     ]), key}
  end

  # A server certificate for `host`, signed by the authority `{_ca_der, ca_key}`, valid in `validity`.
  # Gives its DER and key.
  defp issue(host, {_ca_der, ca_key}, validity \\ @valid) do
    key = gen_key()
    san = [{:Extension, @san, false, [{:dNSName, String.to_charlist(host)}]}]

    {certificate(host, key, @authority, ca_key, validity, san), key}
  end

  defp gen_key, do: :public_key.generate_key({:rsa, 2048, 65_537})

  defp certificate(subject, key, issuer, issuer_key, {not_before, not_after}, extensions) do
    {:RSAPrivateKey, _version, modulus, exponent, _d, _p, _q, _e1, _e2, _c, _other} = key

    tbs =
      {:OTPTBSCertificate, :v3, System.unique_integer([:positive]),
       {:SignatureAlgorithm, @sha256_rsa, :asn1_NOVALUE}, name(issuer),
       {:Validity, {:utcTime, not_before}, {:utcTime, not_after}}, name(subject),
       {:OTPSubjectPublicKeyInfo, {:PublicKeyAlgorithm, @rsa, :NULL},
        {:RSAPublicKey, modulus, exponent}}, :asn1_NOVALUE, :asn1_NOVALUE, extensions}

    :public_key.pkix_sign(tbs, issuer_key)
  end

  defp name(common_name),
    do: {:rdnSequence, [[{:AttributeTypeAndValue, @common_name, {:utf8String, common_name}}]]}
end
