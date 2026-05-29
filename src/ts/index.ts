#!/usr/bin/env node

/**
 * HL7/FHIR Mock Data Generator - TypeScript CLI
 * 使用 commander + chalk 实现的命令行界面
 */

import { Command } from 'commander';
import chalk from 'chalk';
import ora from 'ora';
import { spawn } from 'child_process';
import * as path from 'path';
import * as fs from 'fs';

const program = new Command();

// 查找配置文件
function findConfigFile(): string | null {
  const possiblePaths = [
    'config.yaml',
    'config.yml',
    'config.json',
    './hl7mock.yaml',
    './hl7mock.yml'
  ];

  for (const p of possiblePaths) {
    if (fs.existsSync(p)) {
      return p;
    }
  }
  return null;
}

// 调用 Python 后端
function callPythonBackend(args: string[]): Promise<string> {
  return new Promise((resolve, reject) => {
    const pythonCmd = process.platform === 'win32' ? 'python' : 'python3';
    // __dirname in dist/index.js is .../hl7-fhir-mock-generator/dist
    // So .. gets us to hl7-fhir-mock-generator, then src/python/cli.py
    const cliPath = path.join(__dirname, '..', 'src', 'python', 'cli.py');

    const proc = spawn(pythonCmd, [cliPath, ...args], {
      cwd: path.join(__dirname, '..')
    });

    let stdout = '';
    let stderr = '';

    proc.stdout.on('data', (data) => {
      stdout += data.toString();
    });

    proc.stderr.on('data', (data) => {
      stderr += data.toString();
    });

    proc.on('close', (code) => {
      if (code === 0) {
        resolve(stdout);
      } else {
        reject(new Error(stderr || `Python 进程退出码: ${code}`));
      }
    });

    proc.on('error', (err) => {
      reject(err);
    });
  });
}

program
  .name('hl7mock')
  .description('HL7/FHIR Mock Data Generator - 生成模拟测试数据')
  .version('1.0.0');

// generate 子命令
program
  .command('generate')
  .description('生成 Mock HL7/FHIR 消息')
  .option('-s, --schema <path>', 'Schema 文件路径 (HL7/FHIR)')
  .option('-o, --output <path>', '输出文件路径', 'output.txt')
  .option('-c, --count <number>', '生成消息数量', '1')
  .option('-t, --type <type>', 'HL7 消息类型 (如 ADT^A01, ORU^R01)', 'ADT^A01')
  .option('-b, --boundary-ratio <ratio>', '边界案例比例 (0.0-1.0)', '0.0')
  .option('-d, --distribution <path>', '分布数据文件路径')
  .option('-C, --config <path>', '配置文件路径')
  .action(async (options) => {
    const spinner = ora({
      text: chalk.cyan('正在生成 Mock 数据...'),
      spinner: 'dots'
    }).start();

    try {
      const args = ['generate'];
      if (options.schema) args.push('--schema', options.schema);
      if (options.output) args.push('--output', options.output);
      if (options.count) args.push('--count', options.count);
      if (options.type) args.push('--type', options.type);
      if (options.boundaryRatio) args.push('--boundary-ratio', options.boundaryRatio);
      if (options.distribution) args.push('--distribution', options.distribution);
      if (options.config) args.push('--config', options.config);

      const result = await callPythonBackend(args);
      spinner.succeed(chalk.green('生成完成!'));
      console.log(result);
    } catch (err: any) {
      spinner.fail(chalk.red('生成失败'));
      console.error(chalk.red(err.message));
      process.exit(1);
    }
  });

// schema 子命令
program
  .command('schema')
  .description('显示 Schema 定义')
  .option('-s, --schema <path>', 'Schema 文件路径')
  .option('--segment <name>', '显示指定段定义')
  .action(async (options) => {
    const spinner = ora({
      text: chalk.cyan('正在解析 Schema...'),
      spinner: 'dots'
    }).start();

    try {
      const args = ['schema'];
      if (options.schema) args.push('--schema', options.schema);
      if (options.segment) args.push('--segment', options.segment);

      const result = await callPythonBackend(args);
      spinner.succeed(chalk.green('Schema 解析完成!'));
      console.log(result);
    } catch (err: any) {
      spinner.fail(chalk.red('Schema 解析失败'));
      console.error(chalk.red(err.message));
      process.exit(1);
    }
  });

// distribution 子命令
program
  .command('distribution')
  .description('从历史消息学习数据分布')
  .requiredOption('-i, --input <path>', '输入消息文件')
  .option('-o, --output <path>', '输出分布文件')
  .action(async (options) => {
    const spinner = ora({
      text: chalk.cyan('正在学习数据分布...'),
      spinner: 'dots'
    }).start();

    try {
      const args = ['distribution'];
      if (options.input) args.push('--input', options.input);
      if (options.output) args.push('--output', options.output);

      const result = await callPythonBackend(args);
      spinner.succeed(chalk.green('分布学习完成!'));
      console.log(result);
    } catch (err: any) {
      spinner.fail(chalk.red('分布学习失败'));
      console.error(chalk.red(err.message));
      process.exit(1);
    }
  });

// validate 子命令
program
  .command('validate')
  .description('验证消息是否符合 Schema')
  .requiredOption('-m, --message <path>', '要验证的消息文件')
  .action(async (options) => {
    const spinner = ora({
      text: chalk.cyan('正在验证消息...'),
      spinner: 'dots'
    }).start();

    try {
      const args = ['validate'];
      if (options.message) args.push('--message', options.message);

      const result = await callPythonBackend(args);
      spinner.succeed(chalk.green('验证完成!'));
      console.log(result);
    } catch (err: any) {
      spinner.fail(chalk.red('验证失败'));
      console.error(chalk.red(err.message));
      process.exit(1);
    }
  });

// info 子命令
program
  .command('info')
  .description('显示配置信息')
  .option('-C, --config <path>', '配置文件路径')
  .action(async (options) => {
    try {
      const args = ['info'];
      if (options.config) args.push('--config', options.config);

      const result = await callPythonBackend(args);
      console.log(result);
    } catch (err: any) {
      console.error(chalk.red(err.message));
      process.exit(1);
    }
  });

program.parse();