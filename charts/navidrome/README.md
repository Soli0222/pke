# navidrome

![Version: 2.8.4](https://img.shields.io/badge/Version-2.8.4-informational?style=flat-square) ![Type: application](https://img.shields.io/badge/Type-application-informational?style=flat-square) ![AppVersion: 0.66.0](https://img.shields.io/badge/AppVersion-0.66.0-informational?style=flat-square)

A Helm chart for Navidrome - A modern Music Server and Streamer

Use `config.recentlyAddedBy` instead of `config.recentlyAddedByModTime`. If only the deprecated value is set, `true` maps to `modtime` and `false` maps to `scan`. To sort by file birth time, set `config.recentlyAddedBy` to `birth`.

## Values

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| affinity | object | `{}` |  |
| automountServiceAccountToken | bool | `false` | Automatically mount a Kubernetes API token in workload pods. |
| config.address | string | `""` |  |
| config.agents | string | `"deezer,listenbrainz"` | Metadata agents; Last.fm scrobbling is configured separately. |
| config.albumPlayCountMode | string | `"absolute"` |  |
| config.artistArtPriority | string | `"artist.*, album/artist.*, external"` |  |
| config.artistImageFolder | string | `""` |  |
| config.authRequestLimit | int | `5` |  |
| config.authWindowLength | string | `"20s"` |  |
| config.autoCreateUsers | bool | `true` | Allow plugin logins and ExtAuth to create users. |
| config.autoImportPlaylists | bool | `true` |  |
| config.autoTranscodeDownload | bool | `false` |  |
| config.backup.count | int | `0` |  |
| config.backup.path | string | `""` |  |
| config.backup.schedule | string | `""` |  |
| config.baseUrl | string | `""` |  |
| config.cacheFolder | string | `""` |  |
| config.clientIPHeader | string | `""` | Client IP header from a trusted proxy; empty uses Navidrome's header priority. |
| config.coverArtPriority | string | `"cover.*, folder.*, front.*, embedded, external"` |  |
| config.coverArtQuality | int | `75` |  |
| config.dataFolder | string | `"/data"` |  |
| config.deezer.enabled | bool | `true` |  |
| config.deezer.language | string | `"en"` |  |
| config.defaultDownloadableShare | bool | `false` |  |
| config.defaultDownsamplingFormat | string | `"opus"` |  |
| config.defaultLanguage | string | `"ja"` |  |
| config.defaultPlaylistPublicVisibility | bool | `false` |  |
| config.defaultShareExpiration | string | `"8760h"` |  |
| config.defaultTheme | string | `"Dark"` |  |
| config.defaultUIVolume | int | `100` |  |
| config.discArtPriority | string | `"disc*.*, cd*.*, dvd*.*"` |  |
| config.enableArtworkPrecache | bool | `true` |  |
| config.enableArtworkUpload | bool | `true` |  |
| config.enableCoverAnimation | bool | `true` |  |
| config.enableDownloads | bool | `true` |  |
| config.enableExternalServices | bool | `true` |  |
| config.enableFavourites | bool | `true` |  |
| config.enableGravatar | bool | `false` |  |
| config.enableInsightsCollector | bool | `true` |  |
| config.enableLogRedacting | bool | `true` |  |
| config.enableM3UExternalAlbumArt | bool | `false` |  |
| config.enableMediaFileCoverArt | bool | `true` |  |
| config.enableReportRealPaths | bool | `true` | Allow the Subsonic API to report real paths to non-admin users. |
| config.enableNaturalSorting | bool | `false` | Sort names and titles naturally (for example, Track 2 before Track 10). |
| config.enableNowPlaying | bool | `true` |  |
| config.enableReplayGain | bool | `true` |  |
| config.enableScheduledDBAnalyze | bool | `true` | Periodically run a full database ANALYZE to refresh query planner statistics. |
| config.enableScrobbleHistory | bool | `true` |  |
| config.enableSharing | bool | `true` |  |
| config.enableStarRating | bool | `true` |  |
| config.enableTranscodingConfig | bool | `false` |  |
| config.enableUserEditing | bool | `true` |  |
| config.enableWebPEncoding | bool | `false` |  |
| config.enabled | bool | `true` |  |
| config.enforceNonRootUser | bool | `false` |  |
| config.extAuth.logoutURL | string | `""` |  |
| config.extAuth.trustedSources | string | `""` |  |
| config.extAuth.userHeader | string | `"Remote-User"` |  |
| config.hidePasswordLogin | bool | `false` | Hide the password form on the login page without disabling password authentication. |
| config.ffmpegPath | string | `""` |  |
| config.gaTrackingID | string | `""` |  |
| config.httpHeaders.frameOptions | string | `"DENY"` |  |
| config.ignoredArticles | string | `"The El La Los Las Le Les Os As O A"` |  |
| config.imageCacheSize | string | `"100MB"` |  |
| config.inspect.backlogLimit | int | `100` |  |
| config.inspect.backlogTimeout | int | `60000000000` |  |
| config.inspect.enabled | bool | `true` |  |
| config.inspect.maxRequests | int | `1` |  |
| config.jellyfin.autoDiscovery | bool | `false` | Answer Jellyfin UDP discovery broadcasts on the local network. |
| config.jellyfin.enabled | bool | `false` | Enable the experimental Jellyfin Music API. |
| config.jellyfin.exposedPublicUsers | string | `""` | Comma-separated usernames exposed by the unauthenticated public users endpoint; empty exposes none. |
| config.jellyfin.maxConcurrentStreams | int | `nil` | Concurrent Jellyfin collection streams; null omits the option and uses Navidrome's dynamic default, max(2, MaxOpenConns/2). |
| config.jellyfin.quickConnect | bool | `true` | Allow Jellyfin Quick Connect sign-in. |
| config.jellyfin.serverName | string | `""` | Server name advertised to Jellyfin clients; empty uses `Navidrome <version>`. |
| config.jukebox.adminOnly | bool | `true` |  |
| config.jukebox.default | string | `""` |  |
| config.jukebox.devices | list | `[]` |  |
| config.jukebox.enabled | bool | `false` |  |
| config.lastfm.apiKey | string | `""` |  |
| config.lastfm.enabled | bool | `true` |  |
| config.lastfm.language | string | `"en"` |  |
| config.lastfm.minScrobbleDuration | string | `"30s"` | Tracks at or below this duration are not scrobbled. Use `"0"` to scrobble all tracks. |
| config.lastfm.scrobbleFirstArtistOnly | bool | `false` |  |
| config.lastfm.secret | string | `""` |  |
| config.listenBrainz.baseURL | string | `"https://api.listenbrainz.org/1/"` |  |
| config.listenBrainz.enabled | bool | `true` |  |
| config.logFile | string | `""` |  |
| config.logLevel | string | `"info"` |  |
| config.lyricsPriority | string | `".ttml,.yaml,.yml,.elrc,.lrc,.srt,.txt,embedded"` |  |
| config.matcher.fuzzyThreshold | int | `85` |  |
| config.matcher.preferStarred | bool | `true` |  |
| config.maxImageSize | string | `"20MB"` | Maximum artwork image size to decode; Navidrome raises this to maxImageUploadSize if lower. |
| config.maxImageUploadSize | string | `"10MB"` |  |
| config.maxSidebarPlaylists | int | `100` |  |
| config.mpvCmdTemplate | string | `"mpv --audio-device=%d --no-audio-display %f --input-ipc-server=%s"` |  |
| config.mpvPath | string | `""` |  |
| config.musicFolder | string | `"/music"` |  |
| config.passwordEncryptionKey | string | `""` |  |
| config.pid.album | string | `"musicbrainz_albumid\|albumartistid,album,albumversion"` | Existing libraries retain their previous grouping on upgrade. |
| config.pid.track | string | `"musicbrainz_trackid|albumid,discnumber,tracknumber,title"` |  |
| config.playlistsPath | string | `""` |  |
| config.plugins.autoReload | bool | `false` |  |
| config.plugins.cacheSize | string | `"200MB"` |  |
| config.plugins.enabled | bool | `true` |  |
| config.plugins.folder | string | `""` |  |
| config.plugins.logLevel | string | `""` |  |
| config.plugins.maxTaskDuration | string | `"1h"` | Maximum run time of a plugin task. |
| config.port | int | `4533` |  |
| config.preferSortTags | bool | `false` |  |
| config.prometheus.enabled | bool | `true` |  |
| config.prometheus.metricsPath | string | `"/metrics"` |  |
| config.prometheus.password | string | `""` |  |
| config.recentlyAddedBy | string | `""` | Date for recently added items: `scan`, `birth`, or `modtime`. Empty uses Navidrome's default (`scan`). |
| config.scanner.artistJoiner | string | `" • "` |  |
| config.scanner.artistSplitExceptions | list | `[]` |  |
| config.scanner.enabled | bool | `true` |  |
| config.scanner.followSymlinks | bool | `true` |  |
| config.scanner.ignoreDotFolders | bool | `true` |  |
| config.scanner.purgeMissing | string | `"never"` |  |
| config.scanner.respectNoMedia | bool | `false` | Skip folders containing a `.nomedia` file and their subfolders. |
| config.scanner.scanOnStartup | bool | `true` |  |
| config.scanner.schedule | string | `"0"` |  |
| config.scanner.watcherWait | string | `"5s"` |  |
| config.search.backend | string | `"fts"` |  |
| config.search.fullString | bool | `false` |  |
| config.sessionTimeout | string | `"48h"` |  |
| config.shareURL | string | `""` |  |
| config.smartPlaylistRefreshDelay | string | `"5s"` |  |
| config.subsonic.appendAlbumVersion | bool | `true` |  |
| config.subsonic.appendSubtitle | bool | `true` |  |
| config.subsonic.artistParticipations | bool | `false` |  |
| config.subsonic.defaultReportRealPath | bool | `false` |  |
| config.subsonic.enableAverageRating | bool | `true` |  |
| config.subsonic.legacyClients | string | `"DSub"` |  |
| config.tags | object | `{}` | Custom tags; optional `browsable` controls whether the experimental API v1 lists their values. |
| config.tlsCert | string | `""` |  |
| config.tlsKey | string | `""` |  |
| config.transcoding.enableCancellation | bool | `false` |  |
| config.transcoding.maxConcurrent | int | `0` |  |
| config.transcoding.maxConcurrentPerUser | int | `0` |  |
| config.transcodingCacheSize | string | `"100MB"` |  |
| config.uiAppendRemixers | bool | `true` | Show remixers after track artists in the Artist column. |
| config.uiCoverArtSize | int | `300` |  |
| config.uiLoginBackgroundUrl | string | `""` |  |
| config.uiPlaybackReportInterval | string | `"1m"` |  |
| config.uiSearchDebounceMs | int | `250` |  |
| config.uiWelcomeMessage | string | `""` |  |
| config.unixSocketPerm | string | `"0660"` |  |
| containerPort | int | `4533` |  |
| env | list | `[]` |  |
| fullnameOverride | string | `""` |  |
| image.pullPolicy | string | `"IfNotPresent"` |  |
| image.repository | string | `"deluan/navidrome"` |  |
| image.tag | string | `""` |  |
| imagePullSecrets | list | `[]` |  |
| ingress.annotations | object | `{}` |  |
| ingress.blockedPaths | list | `[]` |  |
| ingress.className | string | `""` |  |
| ingress.enabled | bool | `true` |  |
| ingress.hosts[0].host | string | `"example.tld"` |  |
| ingress.hosts[0].paths[0].path | string | `"/"` |  |
| ingress.hosts[0].paths[0].pathType | string | `"ImplementationSpecific"` |  |
| ingress.tls | list | `[]` |  |
| livenessProbe | object | `{}` |  |
| nameOverride | string | `""` |  |
| nodeSelector | object | `{}` |  |
| persistence.data.accessModes[0] | string | `"ReadWriteOnce"` |  |
| persistence.data.enabled | bool | `true` |  |
| persistence.data.existingClaim | string | `""` |  |
| persistence.data.size | string | `"10Gi"` |  |
| persistence.data.storageClass | string | `""` |  |
| persistence.music.accessModes[0] | string | `"ReadWriteOnce"` |  |
| persistence.music.createPv | bool | `false` |  |
| persistence.music.enabled | bool | `true` |  |
| persistence.music.existingClaim | string | `""` |  |
| persistence.music.existingVolume | string | `""` |  |
| persistence.music.nfs.mountOptions[0] | string | `"nfsvers=4.1"` |  |
| persistence.music.nfs.path | string | `""` |  |
| persistence.music.nfs.server | string | `""` |  |
| persistence.music.size | string | `"50Gi"` |  |
| persistence.music.storageClass | string | `""` |  |
| podAnnotations | object | `{}` |  |
| podLabels | object | `{}` |  |
| podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| readinessProbe | object | `{}` |  |
| replicaCount | int | `1` |  |
| resources | object | `{}` |  |
| securityContext.allowPrivilegeEscalation | bool | `false` |  |
| securityContext.capabilities.drop[0] | string | `"ALL"` |  |
| service.port | int | `4533` |  |
| service.targetPort | int | `4533` |  |
| service.type | string | `"ClusterIP"` |  |
| serviceAccount.annotations | object | `{}` |  |
| serviceAccount.create | bool | `false` |  |
| serviceAccount.name | string | `""` |  |
| strategy | object | `{}` | Deployment strategy. Use Recreate so that two pods never open the SQLite database at once. |
| serviceMonitor.annotations | object | `{}` |  |
| serviceMonitor.enabled | bool | `false` |  |
| serviceMonitor.interval | string | `"30s"` |  |
| serviceMonitor.jobLabel | string | `""` |  |
| serviceMonitor.labels | object | `{}` |  |
| serviceMonitor.metricRelabelings | list | `[]` |  |
| serviceMonitor.namespace | string | `""` |  |
| serviceMonitor.relabelings | list | `[]` |  |
| serviceMonitor.scrapeTimeout | string | `"10s"` |  |
| serviceMonitor.selector | object | `{}` |  |
| tolerations | list | `[]` |  |

----------------------------------------------
Autogenerated from chart metadata using [helm-docs v1.14.2](https://github.com/norwoodj/helm-docs/releases/v1.14.2)
