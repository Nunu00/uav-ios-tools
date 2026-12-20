#import <Foundation/Foundation.h>
#import <UIKit/UIKit.h>

// RedFlyMods — Fase 3 (piloti WallpaperPack + AircraftLed).
// CONFERMATO (Fase 2): nAsset = sostituzione prefisso asset se basename in
// {main_page_background{0..3,default}.webp}: stock -> "expansion/internal/main_img/",
// RedFly -> "redfly/wallpapers/redfly/". Nessuna rotazione in C++: la sceglie DJI.
// CONFERMATO: nTarget(on)=0xEF, nTarget(off)=0x00; nHashes={0xf315914e, 0xedce59a2};
// nPacket = [hash LE 4B][0xEF|0x00] (5B) o [hash LE] (4B, lettura);
// cert atteso (SHA-256 hex DJI): e49117adde28ef0252ddf7e3b35d4a399c7dc9001cbf0748d526e36ea3717e18.

NS_ASSUME_NONNULL_BEGIN

@interface RFMods : NSObject
+ (BOOL)stockWallpapers;               // NSUserDefaults "redfly_appearance.stock_wallpapers", default YES
+ (void)setStockWallpapers:(BOOL)stock;
+ (NSString *)assetPathForBasename:(NSString *)basename; // "" se basename non noto
+ (UIImage *)redflyImageForBasename:(NSString *)basename;
@end

@interface RFLed : NSObject
+ (int)nTarget:(BOOL)on;
+ (NSData *)nPacketHash:(uint32_t)hash value:(int)value; // value -1=read, 0/1=write
+ (BOOL)writeLEDs:(BOOL)on; // SDK path: UAVKeyManager.x(UAVKey.i(info(...LEDsSettings)), obj)
@end

NS_ASSUME_NONNULL_END
