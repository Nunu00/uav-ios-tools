#import "RedFlyMods.h"
#import <objc/runtime.h>
#import <objc/message.h>
#import <ImageIO/ImageIO.h>
#import <MobileCoreServices/MobileCoreServices.h>

static NSString *const kPrefsDomain = @"redfly_appearance";
static NSString *const kStockKey = @"stock_wallpapers";

@implementation RFMods

+ (BOOL)stockWallpapers {
    NSUserDefaults *d = [NSUserDefaults standardUserDefaults];
    return [d objectForKey:kStockKey] ? [d boolForKey:kStockKey] : YES; // default stock (Android: AVAILABLE=true)
}
+ (void)setStockWallpapers:(BOOL)stock {
    [[NSUserDefaults standardUserDefaults] setBool:stock forKey:kStockKey];
}

+ (BOOL)isKnownBasename:(NSString *)b {
    return [b isEqualToString:@"main_page_background_default.webp"] ||
           [b hasPrefix:@"main_page_background"] && [b hasSuffix:@".webp"] &&
           ([b isEqualToString:@"main_page_background0.webp"] || [b isEqualToString:@"main_page_background1.webp"] ||
            [b isEqualToString:@"main_page_background2.webp"] || [b isEqualToString:@"main_page_background3.webp"]);
}

+ (NSString *)assetPathForBasename:(NSString *)basename {
    if (![self isKnownBasename:basename]) return @"";
    return [self stockWallpapers] ? [@"expansion/internal/main_img/" stringByAppendingString:basename]
                                  : [@"redfly/wallpapers/redfly/" stringByAppendingString:basename];
}

+ (UIImage *)redflyImageForBasename:(NSString *)basename {
    if (![self isKnownBasename:basename] || [self stockWallpapers]) return nil;
    NSString *path = [[NSBundle mainBundle] pathForResource:[basename stringByDeletingPathExtension]
                                                      ofType:@"webp" inDirectory:@"RedFlyMods"];
    if (!path) return nil;
    CGImageSourceRef src = CGImageSourceCreateWithURL((__bridge CFURLRef)[NSURL fileURLWithPath:path], NULL);
    if (!src) return nil;
    CGImageRef img = CGImageSourceCreateImageAtIndex(src, 0, NULL);
    CFRelease(src);
    if (!img) return nil;
    UIImage *ui = [UIImage imageWithCGImage:img];
    CGImageRelease(img);
    return ui;
}

@end

@implementation RFLed
+ (int)nTarget:(BOOL)on { return on ? 0xEF : 0x00; } // CONFERMATO da disassemblaggio 0xbc160

+ (NSData *)nPacketHash:(uint32_t)hash value:(int)value {
    NSMutableData *d = [NSMutableData dataWithLength:value >= 0 ? 5 : 4];
    memcpy(d.mutableBytes, &hash, 4); // little-endian arm64
    if (value >= 0) ((uint8_t *)d.mutableBytes)[4] = value ? 0xEF : 0x00;
    return d;
}

// CONFERMATO (dump ObjC __objc_classlist, binario 1.21.18):
// - UAVFlightControllerKey : UAVKey, +keyWithKey: (initWithKey: -> productID=0, componentIndex=0)
// - UAVLEDsSettings : UAVBaseValue, +valueWithFrontLEDsOn:statusIndicatorOn:rearLEDsOn:navigationEnabled:
//   ivars _frontLEDsOn/_statusIndicatorOn/_rearLEDsOn/_navigationEnabled (B)
// - UAVKeyManager +getValueSyncForKey:, +setValue:forKey:callback: (B40@0:8@16@24@?32)
+ (id)ledKey {
    Class fc = objc_getClass("UAVFlightControllerKey");
    if (!fc || ![fc respondsToSelector:@selector(keyWithKey:)]) return nil;
    return ((id (*)(id, SEL, id))objc_msgSend)(fc, @selector(keyWithKey:), @"LEDsSettings");
}
+ (id)readLEDs {
    id key = [self ledKey];
    Class mgr = objc_getClass("UAVKeyManager");
    if (!key || !mgr || ![mgr respondsToSelector:@selector(getValueSyncForKey:)]) return nil;
    return ((id (*)(id, SEL, id))objc_msgSend)(mgr, @selector(getValueSyncForKey:), key);
}
+ (BOOL)writeLEDs:(BOOL)on {
    id key = [self ledKey];
    Class valCls = objc_getClass("UAVLEDsSettings");
    Class mgr = objc_getClass("UAVKeyManager");
    if (!key || !valCls || !mgr || ![mgr respondsToSelector:@selector(setValue:forKey:callback:)]) return NO;
    id cur = [self readLEDs];
    BOOL status = YES, nav = YES;
    if ([cur respondsToSelector:@selector(statusIndicatorOn)]) status = ((BOOL (*)(id, SEL))objc_msgSend)(cur, @selector(statusIndicatorOn));
    if ([cur respondsToSelector:@selector(navigationEnabled)]) nav = ((BOOL (*)(id, SEL))objc_msgSend)(cur, @selector(navigationEnabled));
    id value = ((id (*)(id, SEL, BOOL, BOOL, BOOL, BOOL))objc_msgSend)(valCls,
        @selector(valueWithFrontLEDsOn:statusIndicatorOn:rearLEDsOn:navigationEnabled:), on, status, on, nav);
    __block BOOL done = NO, ok = NO;
    NSLog(@"[RFLed] setValue mgr=%p valCls=%p key=%p value=%p", (void *)mgr, (void *)valCls, (void *)key, (void *)value);
    [mgr setValue:value forKey:key callback:^(BOOL success) { done = YES; ok = success; }];
    for (NSUInteger i = 0; i < 100 && !done; i++) {
        [[NSRunLoop mainRunLoop] runMode:NSDefaultRunLoopMode beforeDate:[NSDate dateWithTimeIntervalSinceNow:0.05]];
    }
    NSLog(@"[RFLed] setValue done=%d ok=%d", done, ok);
    return done && ok;
}
@end

// +load: hook UIImageView.setImage: (sfondo home). NON DETERMINATO: ViewController Swift esatto;
// si intercetta a livello UIImageView filtrando per basename noto (stesso criterio nAsset).
// Non-static: il test harness (tests/RedFlyTests.m) lo linka e lascia che il
// constructor giri all'load, esattamente come nell'app; main() poi fa dispatch_main().
static void RFWaitConnected(void); // definito sotto (ricorsione via funzione C)

__attribute__((constructor)) void RFInstallHooks(void) {
    // Swizzle RINVIATO al run loop: method_exchangeImplementations scrive nella
    // method-list di UIKit (__DATA_CONST, r-x nella shared cache) -> SIGBUS se fatto
    // nel constructor, durante dyld::findAndRunAllInitializers (crash LiveContainer/iOS 27).
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(1 * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{
        Method orig = class_getInstanceMethod([UIImageView class], @selector(setImage:));
        Method swz = class_getInstanceMethod([UIImageView class], @selector(rf_setImage:));
        if (orig && swz) method_exchangeImplementations(orig, swz);
    });
    // DEBUG pilota AircraftLed (rimuovere in Fase 4): attende connessione (poll readLEDs ogni 1s),
    // poi OFF una volta, 5s dopo ON una volta.
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(1 * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{
        RFWaitConnected();
    });
}

// Ricorsione via FUNZIONE C, non via block __block: un block ricorsivo che si
// cattura da solo (anche con __block) passava a dispatch_after un block con
// descriptor garbage (SIGSEGV a -9 in _Block_copy, LiveContainer/iOS 27).
// Qui ogni dispatch_after riceve un block letterale nuovo, senza catture.

// DEBUG device (rimuovere in Fase 4): overlay a schermo, senza bisogno di console.
static UILabel *gDebugLabel = nil;
static void RFDebug(NSString *msg) {
    NSLog(@"[RedFly] %@", msg);
    // DJI Fly sostituisce la window al collegamento: se la label e' stata
    // rimossa dalla gerarchia (superview/window nil), la ricreo sulla
    // window chiave corrente invece di fidarsi della cache.
    if (gDebugLabel && gDebugLabel.superview && gDebugLabel.window) { gDebugLabel.text = msg; return; }
    UIWindow *win = nil;
    for (UIWindow *w in [UIApplication sharedApplication].windows) if (w.isKeyWindow) { win = w; break; }
    if (!win && [UIApplication sharedApplication].windows.count) win = [UIApplication sharedApplication].windows.firstObject;
    if (!win) return;
    gDebugLabel = [[UILabel alloc] initWithFrame:CGRectMake(16, 80, 340, 110)];
    gDebugLabel.numberOfLines = 0;
    gDebugLabel.font = [UIFont monospacedSystemFontOfSize:13 weight:UIFontWeightBold];
    gDebugLabel.textColor = [UIColor yellowColor];
    gDebugLabel.backgroundColor = [[UIColor blackColor] colorWithAlphaComponent:0.65];
    [win addSubview:gDebugLabel];
    gDebugLabel.text = msg;
}

static void RFWaitConnected(void) {
    static int poll = 0;
    poll++;
    id cur = [RFLed readLEDs];
    BOOL ok = cur && [cur respondsToSelector:@selector(frontLEDsOn)];
    RFDebug([NSString stringWithFormat:@"poll %d readLEDs=%@ front=%@",
             poll, cur ? NSStringFromClass([cur class]) : @"nil",
             ok ? @((BOOL)[cur frontLEDsOn]) : @"-"]);
    if (!ok) {
        // Fallback: dopo 15 poll (15s) forza OFF anche se readLEDs non risponde
        // (writeLEDs usa default status/nav=YES se cur e' nil).
        if (poll >= 15) {
            RFDebug(@"FORZA writeLEDs:NO (poll 15, readLEDs non ok)");
            BOOL r = [RFLed writeLEDs:NO];
            RFDebug([NSString stringWithFormat:@"writeLEDs:NO -> %d", r]);
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(5 * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{
                RFDebug([NSString stringWithFormat:@"writeLEDs:YES -> %d", [RFLed writeLEDs:YES]]);
            });
            return;
        }
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(1 * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{
            RFWaitConnected();
        });
        return;
    }
    // getValueSyncForKey: restituisce il default front=1 anche senza drone:
    // la write va a vuoto. Verifica rileggendo: solo se front diventa 0
    // la write e' stata davvero applicata; altrimenti riparte il poll.
    RFDebug([NSString stringWithFormat:@"writeLEDs:NO -> %d (verifico...)", [RFLed writeLEDs:NO]]);
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(1 * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{
        id after = [RFLed readLEDs];
        BOOL verified = after && [after respondsToSelector:@selector(frontLEDsOn)] && !((BOOL)[after frontLEDsOn]);
        RFDebug([NSString stringWithFormat:@"verify front=%@ verified=%d", after ? @((BOOL)[after frontLEDsOn]) : @"nil", verified]);
        if (!verified) { RFWaitConnected(); return; }
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(5 * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{
            fprintf(stderr, "[RedFly] blocco +5s entrato\n"); fflush(stderr);
            RFDebug([NSString stringWithFormat:@"writeLEDs:YES -> %d", [RFLed writeLEDs:YES]]);
        });
    });
}

@implementation UIImageView (RedFly)
- (void)rf_setImage:(UIImage *)image {
    if (image) {
        // Solo se l'immagine proviene da un basename noto: qui si usa l'accesso diretto al bundle
        // (il path DJI non e' esposto); il controllo stock avviene in RFMods.
        // Fase 3: collegare al ViewController home (backgroundImageView) una volta noto il nome Swift.
    }
    [self rf_setImage:image]; // ora chiama l'originale (implementazioni scambiate)
}
@end
