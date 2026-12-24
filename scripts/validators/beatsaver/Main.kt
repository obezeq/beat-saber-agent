package cli

import io.beatmaps.common.beatsaber.BMConstraintViolation
import io.beatmaps.common.checkParity
import io.beatmaps.common.jsonClient
import io.beatmaps.common.or
import io.beatmaps.common.zip.ZipHelper.Companion.openZip
import io.beatmaps.common.zip.ZipHelperException
import kotlinx.coroutines.runBlocking
import org.valiktor.ConstraintViolationException
import org.valiktor.i18n.toMessage
import java.io.File
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.util.Locale
import kotlin.system.exitProcess

/** Runs BeatSaver's own upload validation (validateFiles) on a COPY of each zip. */
fun main(args: Array<String>) {
    if (args.isEmpty()) { System.err.println("usage: beatsaver-validate <map.zip>..."); exitProcess(2) }
    Locale.setDefault(Locale.ENGLISH)
    java.util.logging.LogManager.getLogManager().reset()
    var failed = false
    args.forEach { arg ->
        val src = File(arg)
        println("== ${src.name} (${"%.2f".format(src.length() / 1048576.0)} MiB; default account limit 15 MiB)")
        if (src.length() > 15L * 1024 * 1024) { println("  REJECT: Zip file too big"); failed = true }
        val tmp = File.createTempFile("bsv", ".zip").also { it.deleteOnExit() }
        Files.copy(src.toPath(), tmp.toPath(), StandardCopyOption.REPLACE_EXISTING)
        try {
            val info = runBlocking { openZip(tmp) { validateFiles(initValidation(5L * 1024 * 1024), jsonClient) } }
            println("  ACCEPT: digest=${info.digest} duration=${info.duration}s cover=${info.thumbnail.size()}B previewMp3=${info.preview.size()}B")
            println("  title=\"${info.mapInfo.getSongName()}\" sub=\"${info.mapInfo.getSubName()}\" artist=\"${info.mapInfo.getSongAuthorName()}\" mapper=\"${info.mapInfo.getLevelAuthorNamesString()}\" bpm=${info.mapInfo.getBpm()}")
            info.diffs.forEach { (char, diffs) ->
                diffs.forEach { (di, d) ->
                    val pr = checkParity(d)
                    println("  $char/${di.enumValue()}: v${d.version.or("?")} notes=${d.noteCount()} bombs=${d.bombCount()} arcs=${d.arcCount()} chains=${d.chainCount()} walls=${d.obstacleCount()} events=${info.lights[char]?.get(di)?.eventCount()} nps=${"%.2f".format(d.mappedNps(info.songLengthInfo!!))} njs=${di.noteJumpMovementSpeed.or(0f)} env=${info.mapInfo.getEnvironment(di.environmentIndex.or(-1))} label=${di.customData.orNull()?.difficultyLabel?.orNull()} maxScore=${d.maxScore()} parity[errors=${pr.errors} warnings=${pr.warnings} resets=${pr.info}]")
                }
            }
        } catch (e: ConstraintViolationException) {
            failed = true
            println("  REJECT: ${e.constraintViolations.size} violation(s)")
            e.constraintViolations.take(50).forEach { v ->
                val m = if (v is BMConstraintViolation) v.toMessage("messages") else v.toMessage("messages")
                println("    ${m.property}: ${m.message}  (value=${m.value.toString().take(80)})")
            }
        } catch (e: ZipHelperException) {
            failed = true; println("  REJECT: ${e.msg}")
        } catch (e: Exception) {
            failed = true; println("  REJECT/ERROR: $e")
        }
    }
    exitProcess(if (failed) 1 else 0)
}
