import Foundation

/// What `tacet --version` prints (DRY-2067).
///
/// `build-app.sh` writes `TacetVersion` into the bundle's Info.plist: the
/// plain version for a build from a release tag (`0.1.5`), what `git describe`
/// says for one past it (`0.1.4-6-g6bac170`). CFBundleShortVersionString stays
/// numeric for Apple's tools, so it can't carry that.
public enum BuildVersion {
    public static let key = "TacetVersion"

    public static func describe(_ info: [String: Any]?) -> String {
        if let version = info?[key] as? String, !version.isEmpty { return version }
        if let version = info?["CFBundleShortVersionString"] as? String {
            return "\(version) (no source version recorded)"
        }
        return "unknown (not running from Tacet.app)"
    }
}
