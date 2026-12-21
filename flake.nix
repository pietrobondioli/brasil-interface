{
  description = "brasil-interface: Brazilian data in 10 languages, one spec";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forAll = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      devShells = forAll (pkgs:
        let
          # Every shell gets the repo tools: make, python (scripts/, tools/), gitleaks, actionlint.
          py = pkgs.python3.withPackages (ps: with ps; [ jsonschema pytest pytest-cov ]);
          base = with pkgs; [ gnumake py git gitleaks actionlint jq ];
          langs = with pkgs; {
            # Repo-wide checks: Python lint and types for scripts/ and tools/, workflow security, dependency audit.
            repo = [ ruff pyright zizmor osv-scanner ];
            tools = [ ruff pyright ];
            ts = [ nodejs_24 ];
            # llvm 23 matches rustc's LLVM; cargo-llvm-cov needs its llvm-cov and llvm-profdata.
            rust = [ cargo rustc clippy rustfmt cargo-llvm-cov cargo-mutants llvmPackages_23.llvm ];
            lean = [ lean4 ];
            python = [ uv ruff pyright ];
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
