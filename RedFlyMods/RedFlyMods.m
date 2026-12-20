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

// SDK path (fallback Android hash==0): UAVKeyManager.x(UAVKey.i(info("UAVFlightControllerKey","LEDsSettings")), obj, cb)
// info(): scansione campi statici della classe uav.sdk.keyvalue.key.<Class> con e()=="LEDsSettings" (Android).
// iOS: classi ObjC UAVKey / UAVKeyInfo / UAVKeyManager + C++ uav::sdk::SetConfigValueHandler<LEDsSettings> (Fase 2).
// NON DETERMINATO: nome esatto della classe ObjC che espone i campi; qui si prova UAVFlightControllerKey.
+ (BOOL)writeLEDs:(BOOL)on {
    Class keyCls = NSClassFromString(@"UAVKey");
    Class mgrCls = NSClassFromString(@"UAVKeyManager");
    if (!keyCls || !mgrCls) return NO;
    SEL infoSel = NSSelectorFromString(@"info");
    id info = nil;
    // Prova: [UAVFlightControllerKey LEDsSettings] se la classe esiste, altrimenti nil.
    Class fc = NSClassFromString(@"UAVFlightControllerKey");
    if (fc && [fc respondsToSelector:infoSel]) info = ((id (*)(id, SEL))objc_msgSend)(fc, infoSel);
    if (!info) return NO; // Fase 3: completare con riflessione sui campi statici (come Android)
    id key = ((id (*)(id, SEL, id))objc_msgSend)(keyCls, @selector(i:), info);
    // Oggetto LEDsSettings: istanza della classe del valore di info; set FrontLEDsOn/RearLEDsOn, preserva gli altri.
    return NO; // TODO Fase 3: costruire oggetto + UAVKeyManager.x(key, obj, callback) con attesa sincrona
}
@end

// +load: hook UIImageView.setImage: (sfondo home). NON DETERMINATO: ViewController Swift esatto;
// si intercetta a livello UIImageView filtrando per basename noto (stesso criterio nAsset).
__attribute__((constructor)) static void RFInstallHooks(void) {
    Method orig = class_getInstanceMethod([UIImageView class], @selector(setImage:));
    Method swz = class_getInstanceMethod([UIImageView class], @selector(rf_setImage:));
    method_exchangeImplementations(orig, swz);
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
