# QBit Build Parent

Version **3.0.0** pairs `com.kingsrook:qbit-build-parent` with `com.kingsrook:qbit-guardrails` at the same version. It imports `com.kingsrook.qqq:qqq-bom-pom:4.3.1`.

## Use the parent

```xml
<parent>
   <groupId>com.kingsrook</groupId>
   <artifactId>qbit-build-parent</artifactId>
   <version>3.0.0</version>
   <relativePath/>
</parent>

<groupId>com.example.qbits</groupId>
<artifactId>my-qbit</artifactId>
<version>1.0.0-SNAPSHOT</version>

<dependencies>
   <dependency>
      <groupId>com.kingsrook.qqq</groupId>
      <artifactId>qqq-backend-core</artifactId>
   </dependency>
</dependencies>
```

Use Java 21 and Maven 3.9.11. Remove older QQQ BOM imports and `qqq.version` overrides when adopting this parent. Applications choose their production QBit versions.

## Verify the parent

Configure Maven to resolve QQQ 4.3.1 from the [QRun-IO Maven registry](https://git.kof22.com/api/packages/QRun-IO/maven). Run these commands from the parent checkout with the same Maven repository settings.

```sh
mvn -B clean install
python scripts/check-parent-consumer.py
```

The consumer test uses a temporary standalone child. It checks Core and guardrails versions on the actual test classpath, then verifies that a malformed stand-in marker and an invalid source header fail their respective checks. Pass Maven options after `--` to use an isolated repository. Branch builds only verify. For the proposed v3.0.0 release under [EX-0023](https://git.kof22.com/KofTwentyTwo/standards/src/branch/main/exceptions/register.md#ex-0023), the maintainer signs the tag. The release provides checksums and CycloneDX inventories without signed artifact or inventory attestations.

Verify the tag with `git verify-tag v3.0.0` using the trusted maintainer key. Download the release assets into one directory and run `sha256sum --check SHA256SUMS` there. Compare both POMs and the Guardrails JAR from Maven with those files and with a clean build of the tagged commit. Checksums alone cannot prove who built the files.

## Build rules

The parent uses Java 21 with `--release`. Checkstyle 14.3.0 checks production and test sources during `validate`. It reads the rules from the guardrails JAR, so a child needs no local rules file. The rules come from `KofTwentyTwo/standards` at `5c88ebd`, under `configs/java/checkstyle/checkstyle.xml`. The adjacent license in the JAR covers the standards additions.

## Release coordination

Children inherit the flatten plugin. It resolves CI-friendly versions such as `${revision}` in `target/flattened-pom.xml` for install and deploy, leaving the source POM unchanged.

Both reactor projects have independent release profiles. Publish them together with the same revision; for an alternate release revision also set `-Dqbit.guardrails.version=<revision>` so the parent's dependency points at that release. The guardrail module deliberately has no parent, avoiding a dependency cycle. Its production dependencies are ArchUnit core 1.5.1, JUnit Jupiter API 6.0.1 and Maven artifact 3.9.16; it does not depend on QQQ. The inherited plugins are Surefire 3.5.6 and Enforcer 3.6.3.

## Architecture guardrails

Version 3 enables G1, G3, G4 and G7 enforcement by default. Existing violations can break the build on upgrade. Set `qbit.guardrails.strictUiApiRoutes=true` to enable the additional runtime route checks.

| Rule | Check |
| --- | --- |
| G1-deps | Enforcer bans cross-qbit dependencies in compile, runtime, provided and system scopes, including transitives, except allow-listed artifacts. Test scope is allowed. |
| G1-arch | ArchUnit checks the qbit's main output for foreign qbit implementation references. Own packages, QQQ, JDK and third-party packages are allowed. |
| G1-literals | Java string literals beginning with another qbit's class/package name obey the same API boundary. Diagnostics include file and line. Comments and character literals are ignored; dynamic string construction is outside this check. |
| G2 | `qbit.guardrails.strictUiApiRoutes=true` forwards `qqq.uiApi.strictRoutes=true` to tests. QQQ 4.1.0-RC.6+ rejects raw UI API routes at server startup. Harmless on older core versions. |
| G3 | A main class referencing `MiddlewareSpecExtension` requires at least one `src/main/resources/openapi/qqq-v1/*.yaml` and a compiled test class referencing `UiApiContract` or `UiApiContractAssertions`. In a Git checkout the YAML must exist in HEAD; source archives are checked for source presence. |
| G4 | Malformed or expired `STAND-IN` markers in main/test Java sources are violations. Untagged stand-in prose is advisory. |
| G7 | Enforcer rejects SNAPSHOT dependencies in `com.kingsrook.qqq` and `com.kingsrook.qbits`, including transitives and test dependencies. Other groups, the project's own SNAPSHOT revision and its parent are not banned. |

Main classes that call Javalin route registration methods and contain string literals starting `/qqq/v1/` are listed as **raw /qqq/v1 routes**. These static findings are always warnings, even with enforcement enabled. Runtime G2 checking provides the authoritative route audit. QBit CI should enable G2. This parent defaults `qbit.guardrails.strictUiApiRoutes` to `false` for the transition.

Configuration properties:

| Property | Default / meaning |
| --- | --- |
| `qbit.guardrails.enforce` | Defaults to `true` and fails on G1, G3, G4 and G7 violations. |
| `qbit.guardrails.allowedQbitArtifacts` | Comma-separated Maven `groupId:artifactId` patterns, with `*` wildcards. Default: `com.kingsrook.qbits:qbit-object-storage,com.kingsrook.qbits:qbit-email,com.kingsrook.qbits:*-api`. Replacing this property replaces the allow-list. |
| `qbit.guardrails.allowedApiPackages` | Comma-separated package prefixes. Default: `com.kingsrook.qbits.objectstorage.api,com.kingsrook.qbits.email.api,com.kingsrook.qbits.assistant.spi`. A trailing `..` is accepted. Package boundaries are exact (`apiInternal` is not `api`). |
| `qbit.guardrails.ownPackage` | Optional JVM/CLI property: fourth segment (e.g. `alerts`) or full `com.kingsrook.qbits.alerts` prefix. Otherwise the most frequent fourth segment among main classes is used, with lexical tie-breaking. |
| `qbit.guardrails.strictUiApiRoutes` | `false`; opt into core's strict runtime route audit in tests. |
| `qbit.guardrails.skip` | Only `-Dqbit.guardrails.skip=true` disables the architecture profile for local diagnosis. Checkstyle runs independently. A skipped check does not satisfy release verification. |

Allowed `*-api` JARs automatically add their actual `com.kingsrook.qbits.<x>.api..` packages, identified using Maven metadata and class entries in the test classpath. An artifact exemption alone does **not** expose its implementation packages: object storage is exempt at the dependency level, while only its configured API package is allowed in code. Test-only qbit implementation dependencies are legal Maven dependencies but still cannot be referenced from main classes.

The parent adds the test JAR and merges Surefire `dependenciesToScan` and system properties through plugin management. Child Surefire settings are preserved; do not replace inherited configuration with `combine.self="override"`. Custom child includes/excludes or skipped tests can prevent discovery; use names matching `*GuardrailTest`. Missing/empty main output passes gracefully, including POM-only children. To run only the inherited tests:

```shell
mvn -B test -DskipTests=false -Dqbit.guardrails.enforce=true -Dtest='*GuardrailTest' -Dsurefire.failIfNoSpecifiedTests=false
```

Enforcer runs at `validate`, with transitive and direct passes because Enforcer 3.6.3's transitive resolver omits optional direct dependencies. The direct pass covers these too. If Enforcer blocks compilation during diagnosis, first record its findings, then use `-Denforcer.skip=true` with the test command to see the independent architecture/source results. That diagnostic command is not a full passing build.

### Stand-in marker grammar

Place each marker on a single Java source line, normally in a comment:

```java
// STAND-IN(core=QRun-IO/qqq#1234, removeBy=4.1.0-RC.6)
// STAND-IN(core=QRun-IO/qbit-x#42, removeBy=4.2.0)
```

The exact case-sensitive grammar is `STAND-IN(core=OWNER/REPO#ISSUE, removeBy=VERSION)`: no whitespace except one space after the comma. OWNER and REPO contain letters, digits, `_`, `.` or `-`; ISSUE is a positive integer; VERSION is `MAJOR.MINOR.PATCH` with optional dot/dash-separated alphanumeric qualifiers (e.g. `-RC.6`). Every marker is checked, including multiple markers on one line. A marker-shaped `stand-in(...)` or `standin(...)` with wrong syntax/case is malformed. Ordinary `stand-in`/`standin` prose without a marker produces only a tagging warning.

The running core version is read from `META-INF/maven/com.kingsrook.qqq/qqq-backend-core/pom.properties`, falling back to `-Dqqq.version=...`. Maven `ComparableVersion` determines expiry: `4.1.0-RC.5 < 4.1.0-RC.6 < 4.1.0`; equality is expired. A marker naming another repository still uses the **QQQ core milestone** for `removeBy`. If no core version is available, valid markers warn that expiry could not be evaluated; malformed markers still violate G4.

## License

### Packaged notices

The packaging change in this source tree copies each consumer's own root
`LICENSE` and `NOTICE` into `META-INF` in main/test archives and Maven shared
archive resources used by source/Javadoc archives. Existing main/test resources
remain included. Consumers must adopt a newly published parent version to receive
this change; the existing public 2.0.0 artifact is unchanged.

The default `qbit.noticesDirectory` is `${project.basedir}`. In a nested module
whose files live at the repository root, set it to `${project.basedir}/..` (adjust
for the actual layout). Do not point it at the build-parent checkout: these are
the consuming project's notices. If a child overrides `<resources>` or
`<testResources>`, retain the inherited shared archive resource directory.

After packaging the consumer, explicitly check every produced archive using
Python 3 and the guard from this checkout:

```bash
mvn -Prelease -DskipTests -Dgpg.skip=true clean package
python3 /path/to/qbit-bom/scripts/check-packaged-notices.py --root . target/*.jar
```

For a multi-module consumer, pass each module's actual JAR paths and its repository
root. The guard rejects missing archives, missing/duplicate entries and changed
notice bytes. Packaging-only checks skip runtime tests; existing tests, review
and release requirements still apply. The publishing workflow does not invoke
this guard automatically.

Licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

## Build and install with QQQ 4.3.1

Use Java 21. Make sure Maven can resolve QQQ 4.3.1.
Run `mvn -B install` from the repository root to test and install the project locally.
Use `com.kingsrook:qbit-build-parent:3.0.0` as the parent of a child project. Run `python scripts/check-parent-consumer.py` to test the installed parent and guardrails together.

The release target is the Product tier of KofTwentyTwo standards 1.2.1. Certification is pending.
See [contribution guidelines](CONTRIBUTING.md) and [security reporting and support](SECURITY.md).
