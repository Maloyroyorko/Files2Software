import java.io.InputStream;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.cert.X509Certificate;
import java.util.HexFormat;
import java.util.Locale;
import java.util.jar.JarFile;

// Verify every non-signature entry and require one matching signer certificate.
class VerifyBundle {
    public static void main(String[] args) throws Exception {
        int verified = 0;
        try (JarFile jar = new JarFile(Path.of(args[0]).toFile(), true)) {
            var entries = jar.entries();
            var names = new java.util.HashSet<String>();
            byte[] buffer = new byte[8192];
            while (entries.hasMoreElements()) {
                var entry = entries.nextElement();
                if (!names.add(entry.getName())) throw new SecurityException("Duplicate entry");
                if (entry.isDirectory()) continue;
                String upper = entry.getName().toUpperCase(Locale.ROOT);
                if (upper.equals("META-INF/MANIFEST.MF")
                    || upper.matches("META-INF/[^/]+\\.(SF|RSA|DSA|EC)")
                    || upper.matches("META-INF/SIG-[^/]+")) continue;
                try (InputStream stream = jar.getInputStream(entry)) {
                    while (stream.read(buffer) != -1) { }
                }
                var signers = entry.getCodeSigners();
                if (signers == null || signers.length != 1) throw new SecurityException("Missing or multiple signers");
                var cert = (X509Certificate)signers[0].getSignerCertPath().getCertificates().get(0);
                cert.checkValidity();
                String hash = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(cert.getEncoded()));
                if (!hash.equalsIgnoreCase(args[1])) throw new SecurityException("Unexpected signer");
                verified++;
            }
        }
        if (verified == 0) throw new SecurityException("No signed entries");
        System.out.println("Verified entries: " + verified);
    }
}
