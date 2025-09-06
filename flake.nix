{
  description = "A simple Python project";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = { self, nixpkgs, flake-utils }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = nixpkgs.legacyPackages.${system};
        
        pythonPackage = pkgs.python3.pkgs.buildPythonApplication rec {
          pname = "crontab-to-launchd";
          version = "0.1.0";
          
          src = ./.;
          
          format = "setuptools";
          
          propagatedBuildInputs = with pkgs.python3.pkgs; [
            # Add Python dependencies here
          ];
          
          # Disable check phase for now
          doCheck = false;
        };
        
      in
      {
        packages = {
          default = pythonPackage;
        };
        
        apps = {
          default = flake-utils.lib.mkApp {
            drv = pkgs.writeShellScriptBin "crontab-to-launchd" ''
              export PYTHONPATH="${self}/src:$PYTHONPATH"
              ${pkgs.python3}/bin/python -m crontab_to_launchd.main "$@"
            '';
          };
          
          test = flake-utils.lib.mkApp {
            drv = pkgs.writeShellScriptBin "run-tests" ''
              ${pkgs.python3}/bin/python -m pytest tests/ -v --color=yes
            '';
          };
        };
        
        devShells = {
          default = pkgs.mkShell {
            buildInputs = with pkgs; [
              python3
              python3.pkgs.pip
              python3.pkgs.setuptools
              python3.pkgs.wheel
              # Add development tools here
              python3.pkgs.black
              python3.pkgs.flake8
              python3.pkgs.pytest
            ];
            
            shellHook = ''
              echo "Python development environment"
              echo "Python version: $(python --version)"
            '';
          };
        };
      });
}