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
          base = with pkgs; [ gnumake python3 git gitleaks actionlint jq ];
          langs = with pkgs; {
            ts = [ nodejs_24 ];
            rust = [ cargo rustc clippy rustfmt ];
            lean = [ lean4 ];
            python = [ python3 uv ruff pyright ];
            java = [ jdk21 maven ];
            php = [ php84 php84Packages.composer ];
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
