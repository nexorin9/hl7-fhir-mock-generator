# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2025-05-30

### Added
- HL7 v2.x Schema Parser (MSH, PID, PV1, OBX, ORC, OBR, NK1, AL1, DG1 segments)
- FHIR R4/R4B JSON Schema Parser (Patient, Observation, Encounter resources)
- Data Distribution Learner for realistic mock data generation
- HL7 Mock Message Generator with boundary case injection
- FHIR Mock Data Generator with resource reference consistency
- Configuration Parser (YAML/JSON)
- Python CLI with click (generate, schema, distribution, validate, info commands)
- TypeScript/Node.js CLI with commander + chalk
- Web interface (HTML + JavaScript)
- Example Schema files and distribution data
- Example message templates (ADT, ORU, ORM for HL7; Patient Bundle, Lab Report for FHIR)
- Logger module with CLI colors and file output
- Custom exception classes (SchemaError, ValidationError, ConfigError, GenerationError)
- Complete generation pipeline (SchemaLoader, DistributionLoader, GeneratorFactory, ValidationStep, OutputWriter)
- Boundary Case Injector for QA robustness testing
- FHIR Resource Reference Resolver with Bundle support
- HL7 Message Splitter with MSH-10 UUID generation
- Python package configuration (pyproject.toml)

### Features
- Support for both HL7 v2.x and FHIR R4/R4B
- Automatic schema type detection
- Boundary case injection (missing required fields, enum overflow, length overflow, data type mismatch, cardinality violation, etc.)
- Security testing injections (null byte, SQL/JSON injection, special characters)
- FHIR resource reference consistency maintenance
- UUID, timestamp, counter-based ID generation
- Multiple output formats (JSON, HL7, TXT)
- Template variable substitution

## [0.0.1] - 2025-05-01

### Added
- Initial project setup
- Basic directory structure