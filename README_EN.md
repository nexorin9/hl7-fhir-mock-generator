# HL7/FHIR Interface Mock Data Generator

Hospital Interface Mock Data Generator - Automatically generates realistic HL7 v2.x and FHIR R4 compliant test data.

## Project Overview

This tool is used in QA testing scenarios before hospital information system interfaces go live. It automatically generates realistic HL7 v2.x and FHIR JSON mock test data. Features:

- **Schema Parsing**: Built-in common segment definitions (MSH, PID, PV1, OBX, ORC, etc.), supports FHIR Profile parsing
- **Data Distribution Learning**: Learns field value distributions from historical messages to generate more realistic data
- **Boundary Case Injection**: Generates test messages that deliberately violate Schema constraints to verify interface robustness
- **CLI + Web Interface**: Supports both command-line and web interface usage

## Tech Stack

- **Python**: Core engine (Schema parsing, data generation, pipeline)
- **TypeScript/Node.js**: CLI user interface

## Quick Start

### Installation

```bash
# Python dependencies
pip install -r requirements.txt

# Node.js dependencies
npm install

# Compile TypeScript
npm run build
```

### Basic Usage

```bash
# Generate HL7 Mock messages
hl7mock generate --schema data/schemas/msh.json --count 10 --output output/

# Generate FHIR Mock data
hl7mock generate --schema data/schemas/patient_fhir.json --count 5 --type fhir

# Learn data distributions
hl7mock distribution --input data/inputs/sample_hl7.txt --output data/distributions/

# Validate message compliance
hl7mock validate --input output.hl7 --schema data/schemas/msh.json
```

## Project Structure

```
hl7-fhir-mock-generator/
├── data/                    # Sample data
│   ├── schemas/            # HL7/FHIR Schema files
│   ├── distributions/      # Data distribution files
│   └── inputs/             # Input samples
├── templates/              # Message templates
├── src/
│   ├── python/             # Python core modules
│   │   ├── hl7/            # HL7 Schema parser
│   │   ├── fhir/           # FHIR Schema parser
│   │   ├── generator/      # Mock data generator
│   │   ├── config/          # Configuration parsing
│   │   ├── distribution/     # Data distribution learning
│   │   └── utils/           # Utility modules
│   └── ts/                 # TypeScript CLI
├── tests/                  # Test suite
└── README.md
```

## Features

### CLI Commands

| Command | Description |
|------|------|
| `hl7mock generate` | Generate Mock messages |
| `hl7mock schema` | Parse and display Schema definitions |
| `hl7mock distribution` | Learn data distributions from historical messages |
| `hl7mock validate` | Validate messages against Schema |

### Boundary Case Injection

Use the `--boundary-ratio` parameter to control the boundary case ratio:

```bash
hl7mock generate --schema data/schemas/msh.json --count 100 --boundary-ratio 0.1
```

### Web Interface

Start the Python HTTP server and access `src/web/index.html`:

```bash
python -m http.server 8080 --directory src/web
```

## Sample Data

This project provides sample Schemas and messages in the `data/` directory:

- `data/schemas/msh.json` - MSH segment definition
- `data/schemas/pid.json` - PID segment definition
- `data/schemas/patient_fhir.json` - FHIR Patient Resource

## License

MIT License

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
