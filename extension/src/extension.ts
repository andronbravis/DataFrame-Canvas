import * as vscode from 'vscode';
import type { Jupyter, Kernel } from '@vscode/jupyter-extension';

export function activate(context: vscode.ExtensionContext) {
    const command = vscode.commands.registerCommand(
        'dataframeCanvas.inspectActiveNotebook',
        inspectActiveNotebook
    );
    context.subscriptions.push(command);
}

async function inspectActiveNotebook(): Promise<void> {
    const notebook = vscode.window.activeNotebookEditor?.notebook;
    if (notebook?.notebookType !== 'jupyter-notebook') {
        void vscode.window.showWarningMessage('Open a Jupyter notebook to inspect it.');
        return;
    }

    const jupyter = vscode.extensions.getExtension<Jupyter>('ms-toolsai.jupyter');
    if (!jupyter?.isActive) {
        void vscode.window.showErrorMessage('The Jupyter extension is unavailable.');
        return;
    }

    let kernel: Kernel | undefined;
    try {
        kernel = await jupyter.exports.kernels.getKernel(notebook.uri);
    } catch (error) {
        const reason = error instanceof Error ? error.message : String(error);
        void vscode.window.showErrorMessage(`Could not retrieve the notebook kernel: ${reason}`);
        return;
    }

    if (vscode.window.activeNotebookEditor?.notebook !== notebook) {
        return;
    }
    if (!kernel) {
        void vscode.window.showWarningMessage('Start the notebook kernel and try again.');
        return;
    }
    if (kernel.language !== 'python') {
        void vscode.window.showWarningMessage(`Select a Python kernel. Current language: ${kernel.language}.`);
        return;
    }

    try {
        const result = await vscode.window.withProgress(
            { location: vscode.ProgressLocation.Notification, title: 'Testing Python kernel', cancellable: true },
            (_, token) => runExperiment(kernel, token)
        );
        if (result !== undefined && vscode.window.activeNotebookEditor?.notebook === notebook) {
            void vscode.window.showInformationMessage(`Python printed: ${result}`);
        }
    } catch (error) {
        const reason = error instanceof Error ? error.message : String(error);
        void vscode.window.showErrorMessage(`Kernel experiment failed: ${reason}`);
    }
}

async function runExperiment(kernel: Kernel, token: vscode.CancellationToken) {
    const outputs = kernel.executeCode('print(2 + 3)', token);
    const decoder = new TextDecoder();
    const stdoutMime = vscode.NotebookCellOutputItem.stdout('').mime;
    let text = '';

    for await (const output of outputs) {
        if (token.isCancellationRequested) {
            return;
        }
        for (const item of output.items) {
            if (item.mime === 'application/vnd.code.notebook.error') {
                throw new Error('Python reported an execution error.');
            }
            if (item.mime === stdoutMime) {
                text += decoder.decode(item.data);
            }
        }
    }

    if (token.isCancellationRequested) {
        return;
    }
    if (!text.trim()) {
        throw new Error('The kernel returned no printed output.');
    }
    return text.trim();
}
