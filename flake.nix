{
  description = "brasil-interface: Brazilian data in 10 languages, one spec";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forAll = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      # The brasili CLI from source: nix run github:brasil-interface/brasil-interface#brasili -- --help
      packages = forAll (pkgs: rec {
        brasili = pkgs.rustPlatform.buildRustPackage {
          pname = "brasili";
          version = (builtins.fromTOML (builtins.readFile ./packages/rust/Cargo.toml)).workspace.package.version;
          src = ./packages/rust;
          cargoLock.lockFile = ./packages/rust/Cargo.lock;
          cargoBuildFlags = [ "-p" "brasili" ];
          # The tests read spec/ (outside src) and call the network; the rust unit's CI runs them.
          doCheck = false;
          # nixpkgs links aws-lc-sys (TLS for the API clients) to its own AWS-LC.
          nativeBuildInputs = [ pkgs.pkg-config ];
          buildInputs = [ pkgs.aws-lc ];
          meta = {
            description = "Command line and MCP server for Brazilian documents, Pix codes and boletos";
            homepage = "https://brasil-interface.com.br/en/cli/";
            license = pkgs.lib.licenses.mit;
            mainProgram = "brasili";
          };
        };
        default = brasili;
      });

      devShells = forAll (pkgs:
        let
          # Every shell gets the repo tools: make, python (scripts/, tools/), gitleaks, actionlint.
          py = pkgs.python3.withPackages (ps: with ps; [ jsonschema pytest pytest-cov ]);
          base = with pkgs; [ gnumake py git gitleaks actionlint jq ];
          langs = with pkgs; {
            # Repo-wide checks: Python lint and types for scripts/ and tools/, workflow security, dependency audit.
            # pwsh runs scripts/test_install_ps1.py, which checks release/cli/install.ps1 on its release choice.
            repo = [ ruff pyright zizmor osv-scanner powershell ];
            tools = [ ruff pyright ];
            ts = [ nodejs_24 ];
            # llvm 23 matches rustc's LLVM; cargo-llvm-cov needs its llvm-cov and llvm-profdata.
            rust = [ cargo rustc clippy rustfmt cargo-llvm-cov cargo-mutants llvmPackages_23.llvm ];
            lean = [ lean4 ];
            python = [ uv ruff pyright ty openssl ];
            java = [ jdk21 maven ];
            # Xdebug gives line and branch coverage (pcov is lines only); also drives Infection.
            php = [ (php84.withExtensions ({ all, enabled }: enabled ++ [ all.xdebug ])) php84Packages.composer ];
            csharp = [ dotnet-sdk_10 ];
            go = [ go golangci-lint gofumpt ];
            ruby = [ ruby_3_4 ];
            dart = [ dart ];
            elixir = [ elixir erlang ];
            docs = [ nodejs_24 ];
          };
          # Host profiles can leak -L/usr/lib and host libs into the shell; native builds must not see them.
          mk = extra: pkgs.mkShell {
            packages = base ++ extra;
            shellHook = "unset NIX_CFLAGS_LINK LD_LIBRARY_PATH";
          };
        in
        (builtins.mapAttrs (_: mk) langs) // {
          default = mk (pkgs.lib.concatLists (builtins.attrValues langs));
        });
    };
}
