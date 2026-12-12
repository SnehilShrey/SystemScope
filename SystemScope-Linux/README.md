# SystemScope

**A modern desktop application for monitoring system performance, hardware information and operating system details.**

SystemScope brings essential computer information together in one unified graphical interface, providing users with an overview of their system and dedicated dashboards for monitoring individual components.

## Editions

SystemScope is planned to have two dedicated editions:

| Edition | Platform | Status |
|---|---|---|
| SystemScope Linux | Ubuntu / Linux | Under Development |
| SystemScope Windows | Windows 10 / 11 | Planned |

Both editions will share the same interface, features and monitoring capabilities, with platform-specific implementations for collecting system information.

## Features

- **Overview** – System specifications and live performance metrics.
- **Processor** – CPU information and utilisation monitoring.
- **Memory** – RAM and swap usage.
- **Graphics** – GPU information and monitoring.
- **Storage** – Storage devices and disk utilisation.
- **Network** – Network information and activity.
- **Battery** – Battery information and status.
- **Processes** – Running process information.
- **Operating System** – OS details, hardware identity and system environment.

## Technology Stack

- Python
- PySide6
- PyQtGraph
- psutil
- NumPy

## Repository Structure

```text
SystemScope/
│
├── SystemScope-Linux/
│   ├── app/
│   ├── tests/
│   ├── requirements.txt
│   └── README.md
│
├── SystemScope-Windows/
│   └── (Planned)
│
├── .gitignore
└── README.md
```

## Getting Started

Choose the edition corresponding to your operating system.

### Linux

Visit the [SystemScope Linux](./SystemScope-Linux/) directory for its source code, dependencies and installation instructions.

### Windows

The Windows edition is planned and will have its own source code, dependencies and installation instructions.

## Development

SystemScope is actively being developed. Features, performance and platform-specific implementations are being refined.

## License

License information will be added before the first public release.