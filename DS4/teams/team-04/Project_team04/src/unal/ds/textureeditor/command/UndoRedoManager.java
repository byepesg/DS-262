package unal.ds.textureeditor.command;

import java.util.ArrayDeque;
import java.util.Deque;

/**
 * Historial con dos pilas (LIFO). push/pop en O(1). Si se supera el límite se descarta el comando
 * más antiguo (fondo de la pila de deshacer), también en O(1) porque la pila es un ArrayDeque.
 */
public class UndoRedoManager {
    private final Deque<Command> undoStack = new ArrayDeque<>();
    private final Deque<Command> redoStack = new ArrayDeque<>();
    private final int limit;

    public UndoRedoManager(int limit) {
        if (limit < 1) throw new IllegalArgumentException("limit debe ser >= 1");
        this.limit = limit;
    }

    /** Registra un comando que YA fue aplicado. Invalida el rehacer. */
    public void push(Command c) {
        undoStack.push(c);
        redoStack.clear();
        if (undoStack.size() > limit) undoStack.removeLast();
    }

    public boolean undo() {
        if (undoStack.isEmpty()) return false;
        Command c = undoStack.pop();
        c.undo();
        redoStack.push(c);
        return true;
    }

    public boolean redo() {
        if (redoStack.isEmpty()) return false;
        Command c = redoStack.pop();
        c.execute();
        undoStack.push(c);
        return true;
    }

    public boolean canUndo() { return !undoStack.isEmpty(); }
    public boolean canRedo() { return !redoStack.isEmpty(); }
    public int undoSize() { return undoStack.size(); }
    public int redoSize() { return redoStack.size(); }

    public void clear() {
        undoStack.clear();
        redoStack.clear();
    }
}
