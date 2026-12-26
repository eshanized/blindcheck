using System.IO;

public static class FileService {
    // Deliberate Layer 3 fixture: Path.Combine discards basePath if userInput is rooted.
    public static string Resolve(string basePath, string userInput) {
        return Path.Combine(basePath, userInput);
    }
}
