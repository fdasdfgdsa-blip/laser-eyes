$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$build=Join-Path $root 'build'
$sdk=Join-Path $env:LOCALAPPDATA 'Android\Sdk'
$bt=Join-Path $sdk 'build-tools\36.0.0'
$jar=Join-Path $sdk 'platforms\android-37.0\android.jar'
New-Item -ItemType Directory -Force "$build\classes" | Out-Null
function AssertSuccess { if($LASTEXITCODE -ne 0){throw "Android build failed"} }
javac -encoding UTF-8 -source 8 -target 8 -classpath $jar -d "$build\classes" "$root\Main.java" "$root\VideoStream.java" "$root\CaptureProfile.java"
AssertSuccess
$classes=(Get-ChildItem "$build\classes" -Recurse -Filter *.class).FullName
& "$bt\d8.bat" --min-api 26 --lib $jar --output $build $classes
AssertSuccess
& "$bt\aapt2.exe" link -I $jar --manifest "$root\AndroidManifest.xml" -o "$build\base.apk"
AssertSuccess
jar uf "$build\base.apk" -C $build classes.dex
AssertSuccess
& "$bt\zipalign.exe" -f 4 "$build\base.apk" "$build\aligned.apk"
AssertSuccess
$keystore="$build\local.p12"
if(!(Test-Path $keystore)){
 [guid]::NewGuid().ToString('N') | Set-Content "$build\sign.pass" -Encoding ascii
 keytool -genkeypair -alias lenslink -keyalg RSA -keysize 3072 -validity 3650 -dname 'CN=Lens Link Local' -keystore $keystore -storepass:file "$build\sign.pass"
 AssertSuccess
}
& "$bt\apksigner.bat" sign --ks $keystore --ks-pass "file:$build\sign.pass" --out "$build\candidate.apk" "$build\aligned.apk"
AssertSuccess
& "$bt\apksigner.bat" verify --verbose "$build\candidate.apk"
AssertSuccess
Copy-Item "$build\candidate.apk" "$root\LensLink.apk" -Force
