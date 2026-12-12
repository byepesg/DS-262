package unal.ds.textureeditor.command;

/** Acción reversible sobre el bloque (patrón Command). */
public interface Command {
    /** Aplica (o reaplica) la acción. */
    void execute();
    /** Revierte la acción. */
    void undo();
}
