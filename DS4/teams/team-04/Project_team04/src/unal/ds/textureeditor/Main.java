package unal.ds.textureeditor;

import javax.swing.SwingUtilities;
import unal.ds.textureeditor.view.MainFrame;
import unal.ds.textureeditor.view.Theme;

public class Main {
    public static void main(String[] args) {
        SwingUtilities.invokeLater(() -> {
            Theme.install();
            EditorState state = new EditorState();
            new MainFrame(state).setVisible(true);
        });
    }
}
