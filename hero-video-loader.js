/**
 * ClinicIQ Solutions - Hero Video Optimizer
 *
 * Fixes mobile autoplay for hero-side-video elements (certified apps showcase video).
 * The full-bleed hero background is now a static poster image (hero-bg-desktop-poster.webp)
 * styled in CSS — the gear-loop background video was removed for Android performance.
 */

class HeroVideoLoader {
  constructor() {
    // Handle the right-side showcase video (certified apps product showcase)
    const sideVideo = document.querySelector('.hero-side-video');
    if (sideVideo) {
      this.setupSideVideo(sideVideo);
    }
  }

  setupSideVideo(video) {
    // Ensure video is properly configured for mobile autoplay
    video.setAttribute('muted', 'muted');
    video.muted = true;
    video.setAttribute('autoplay', 'autoplay');
    video.setAttribute('playsinline', 'playsinline');
    video.setAttribute('webkit-playsinline', 'webkit-playsinline');
    video.setAttribute('loop', 'loop');

    // Single fixed source regardless of screen size — the markup's own
    // sources are already correct, so leave them alone (re-setting the same
    // src and calling load() resets a video that is already playing).

    // Mobile autoplay fix: use a single user interaction to trigger play
    const playPromise = video.play();
    if (playPromise !== undefined) {
      playPromise.catch(() => {
        // Autoplay was blocked, but video is now ready
        // This handler will trigger on first interaction
        const handleInteraction = () => {
          video.play().catch(() => {
            // Still blocked - no further action needed
          });
          document.removeEventListener('touchstart', handleInteraction);
          document.removeEventListener('click', handleInteraction);
        };

        document.addEventListener('touchstart', handleInteraction, { once: true });
        document.addEventListener('click', handleInteraction, { once: true });
      });
    }
  }
}

// Initialize
new HeroVideoLoader();
