// RedFlyTests — harness iOS Simulator (niente telefono, niente drone).
// Linka RedFlyMods.m (il constructor gira all'load, come nell'app), definisce
// stub UAV* e fa dispatch_main(): il poll waitConnected, lo swizzle e le
// scritture LED vengono esercitati davvero. Exit 0 = PASS, !=0 = FAIL/crash.
//
// Build (macos-26, iphonesimulator arm64, vedi .github/workflows/build.yml):
//   xcrun --sdk iphonesimulator clang ... -fsanitize=address,undefined \
//     RedFlyMods/RedFlyMods.m tests/RedFlyTests.m -o build/run_tests_sim
#import "RedFlyMods.h"
#import <dispatch/dispatch.h>
#import <objc/runtime.h>
#import <stdlib.h>

static int gFailReads = 2; // readLEDs -> nil per i primi N poll (drone non connesso)
static int gReadCalls = 0;
static NSMutableArray<NSNumber *> *gWrites;

@interface UAVLEDsSettings : NSObject { BOOL _frontLEDsOn; }
@end
@interface UAVFlightControllerKey : NSObject
@end
@interface UAVKeyManager : NSObject
@end

@implementation UAVLEDsSettings
- (instancetype)init { self = [super init]; if (self) _frontLEDsOn = NO; return self; }
+ (id)valueWithFrontLEDsOn:(BOOL)f statusIndicatorOn:(BOOL)s rearLEDsOn:(BOOL)r navigationEnabled:(BOOL)n {
    UAVLEDsSettings *v = [[self alloc] init];
    v->_frontLEDsOn = f;
    return v;
}
- (BOOL)frontLEDsOn { return _frontLEDsOn; }
- (BOOL)statusIndicatorOn { return YES; }
- (BOOL)navigationEnabled { return YES; }
@end

@implementation UAVFlightControllerKey
+ (id)keyWithKey:(NSString *)key { return [[self alloc] init]; }
@end

@implementation UAVKeyManager
+ (id)getValueSyncForKey:(id)key {
    gReadCalls++;
    if (gReadCalls <= gFailReads) return nil; // simula drone non ancora connesso
    return [[UAVLEDsSettings alloc] init];
}
+ (void)setValue:(id)value forKey:(id)key callback:(void (^)(BOOL))cb {
    fprintf(stderr, "[stub] setValue ENTER value=%p key=%p isa(value)=%p gWrites=%p isa(gWrites)=%p\n",
            (void *)value, (void *)key, *(void **)((char *)value), (void *)gWrites, *(void **)((char *)gWrites)); fflush(stderr);
    BOOL front = [value frontLEDsOn];
    fprintf(stderr, "[stub] front=%d\n", front); fflush(stderr);
    [gWrites addObject:@(front)];
    if (cb) cb(YES);
    fprintf(stderr, "[stub] setValue EXIT\n"); fflush(stderr);
}
@end

static void check(BOOL cond, const char *msg) {
    if (!cond) { fprintf(stderr, "FAIL: %s\n", msg); exit(1); }
}

int main(int argc, const char *argv[]) {
    (void)argc; (void)argv;
    fprintf(stderr, "[test] START\n"); fflush(stderr);
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init]; (void)pool;
    fprintf(stderr, "[test] pool OK\n"); fflush(stderr);
    // RETAIN obbligatorio: [NSMutableArray array] e' autoreleased e il pool
    // del thread principale viene svuotato quando dispatch_main esce
    // (heap-use-after-free in setValue, ASan).
    gWrites = [[NSMutableArray alloc] init];
    const char *envFail = getenv("RF_TEST_FAIL_READS");
    if (envFail) gFailReads = atoi(envFail);

    // --- Logica pura (niente UIKit, niente dispatch) ---
    check([RFLed nTarget:YES] == 0xEF && [RFLed nTarget:NO] == 0x00, "nTarget");
    NSData *pkt = [RFLed nPacketHash:0xf315914eu value:1];
    check([pkt length] == 5, "nPacketHash length 5");
    const uint8_t *b = [pkt bytes];
    check(b[0] == 0x4e && b[1] == 0x91 && b[2] == 0x15 && b[3] == 0xf3 && b[4] == 0xEF, "nPacketHash LE+0xEF");
    check([[RFLed nPacketHash:0x12345678u value:-1] length] == 4, "nPacketHash read length 4");
    check([RFMods isKnownBasename:@"main_page_background0.webp"], "isKnownBasename 0");
    check([RFMods isKnownBasename:@"main_page_background_default.webp"], "isKnownBasename default");
    check(![RFMods isKnownBasename:@"other.webp"], "isKnownBasename other");
    [RFMods setStockWallpapers:YES];
    check([[RFMods assetPathForBasename:@"main_page_background0.webp"] isEqualToString:
           @"expansion/internal/main_img/main_page_background0.webp"], "assetPath stock");
    [RFMods setStockWallpapers:NO];
    check([[RFMods assetPathForBasename:@"main_page_background0.webp"] isEqualToString:
           @"redfly/wallpapers/redfly/main_page_background0.webp"], "assetPath RedFly");
    check([[RFMods assetPathForBasename:@"other.webp"] isEqualToString:@""], "assetPath unknown");
    [RFMods setStockWallpapers:YES];
    NSLog(@"[test] logica pura OK");

    // --- Swizzle: solo log (sul Simulator la method-list e' scrivibile; il SIGBUS
    //     __DATA_CONST r-x e' un fenomeno shared-cache, verificabile solo sul device) ---
    IMP before = method_getImplementation(class_getInstanceMethod([UIImageView class], @selector(setImage:)));
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(2 * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{
        IMP after = method_getImplementation(class_getInstanceMethod([UIImageView class], @selector(setImage:)));
        NSLog(@"[test] swizzle %s (before=%p after=%p)", before != after ? "OK" : "NON FATTO", before, after);
    });

    // --- waitConnected: poll ogni 1s, OFF una volta, ON 5s dopo.
    //     Con il bug __block mancante qui crasha (block NULL) prima dei 10s. ---
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(10 * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{
        if ([gWrites isEqualToArray:@[@NO, @YES]]) {
            NSLog(@"[test] PASS writes=%@ readCalls=%d", gWrites, gReadCalls);
            exit(0);
        }
        NSLog(@"[test] FAIL writes=%@ (atteso @[@NO, @YES]) readCalls=%d", gWrites, gReadCalls);
        exit(1);
    });

    NSLog(@"[test] classi stub: UAVKeyManager=%p UAVLEDsSettings=%p UAVFlightControllerKey=%p",
          (void *)objc_getClass("UAVKeyManager"), (void *)objc_getClass("UAVLEDsSettings"),
          (void *)objc_getClass("UAVFlightControllerKey"));
    dispatch_main(); // pompa la main queue: esegue gli dispatch_after del constructor
    return 1;
}
