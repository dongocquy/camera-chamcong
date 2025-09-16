// PWA Management
class PWAManager {
    constructor() {
        this.deferredPrompt = null;
        this.installButton = null;
        this.init();
    }

    init() {
        this.setupInstallPrompt();
        this.setupServiceWorker();
        this.setupOfflineDetection();
        this.setupAppUpdate();
    }

    setupInstallPrompt() {
        // Listen for the beforeinstallprompt event
        window.addEventListener('beforeinstallprompt', (e) => {
            console.log('PWA: Install prompt triggered');
            e.preventDefault();
            this.deferredPrompt = e;
            this.showInstallButton();
        });

        // Listen for app installed event
        window.addEventListener('appinstalled', (evt) => {
            console.log('PWA: App was installed');
            this.hideInstallButton();
            this.showNotification('Ứng dụng đã được cài đặt thành công!', 'success');
        });
    }

    setupServiceWorker() {
        if ('serviceWorker' in navigator) {
            window.addEventListener('load', () => {
                navigator.serviceWorker.register('/static/sw.js')
                    .then((registration) => {
                        console.log('PWA: Service Worker registered successfully:', registration.scope);
                        this.handleServiceWorkerUpdate(registration);
                    })
                    .catch((error) => {
                        console.error('PWA: Service Worker registration failed:', error);
                    });
            });
        }
    }

    handleServiceWorkerUpdate(registration) {
        registration.addEventListener('updatefound', () => {
            const newWorker = registration.installing;
            newWorker.addEventListener('statechange', () => {
                if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
                    this.showUpdateNotification();
                }
            });
        });
    }

    setupOfflineDetection() {
        window.addEventListener('online', () => {
            console.log('PWA: App is online');
            this.showNotification('Kết nối internet đã được khôi phục', 'success');
            this.updateOnlineStatus(true);
        });

        window.addEventListener('offline', () => {
            console.log('PWA: App is offline');
            this.showNotification('Không có kết nối internet', 'warning');
            this.updateOnlineStatus(false);
        });
    }

    setupAppUpdate() {
        // Check for app updates
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.ready.then((registration) => {
                registration.update();
            });
        }
    }

    showInstallButton() {
        // Create install button if it doesn't exist
        if (!this.installButton) {
            this.installButton = document.createElement('button');
            this.installButton.id = 'pwa-install-btn';
            this.installButton.innerHTML = `
                <svg width="20" height="20" fill="currentColor" viewBox="0 0 20 20">
                    <path d="M3 17a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zM6.293 6.707a1 1 0 010-1.414l3-3a1 1 0 011.414 0l3 3a1 1 0 01-1.414 1.414L11 5.414V13a1 1 0 11-2 0V5.414L7.707 6.707a1 1 0 01-1.414 0z"/>
                </svg>
                Cài đặt App
            `;
            this.installButton.className = 'fixed bottom-4 right-4 bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-full shadow-lg flex items-center space-x-2 z-50 transition-all duration-300';
            
            this.installButton.addEventListener('click', () => {
                this.installApp();
            });

            document.body.appendChild(this.installButton);
        }
        
        this.installButton.style.display = 'flex';
    }

    hideInstallButton() {
        if (this.installButton) {
            this.installButton.style.display = 'none';
        }
    }

    async installApp() {
        if (!this.deferredPrompt) {
            return;
        }

        this.deferredPrompt.prompt();
        const { outcome } = await this.deferredPrompt.userChoice;
        
        if (outcome === 'accepted') {
            console.log('PWA: User accepted the install prompt');
        } else {
            console.log('PWA: User dismissed the install prompt');
        }
        
        this.deferredPrompt = null;
        this.hideInstallButton();
    }

    showUpdateNotification() {
        const notification = document.createElement('div');
        notification.id = 'pwa-update-notification';
        notification.innerHTML = `
            <div class="bg-blue-600 text-white p-4 rounded-lg shadow-lg flex items-center justify-between">
                <div class="flex items-center space-x-3">
                    <svg width="20" height="20" fill="currentColor" viewBox="0 0 20 20">
                        <path d="M4 2a1 1 0 011 1v2.101a7.002 7.002 0 0111.601 2.566 1 1 0 11-1.885.666A5.002 5.002 0 005.999 7H9a1 1 0 010 2H4a1 1 0 01-1-1V3a1 1 0 011-1zm.008 9.057a1 1 0 011.276.61A5.002 5.002 0 0014.001 13H11a1 1 0 110-2h5a1 1 0 011 1v5a1 1 0 11-2 0v-2.101a7.002 7.002 0 01-11.601-2.566 1 1 0 01.61-1.276z"/>
                    </svg>
                    <span>Có phiên bản mới. Nhấn để cập nhật.</span>
                </div>
                <button onclick="pwaManager.updateApp()" class="bg-white text-blue-600 px-3 py-1 rounded text-sm font-medium hover:bg-gray-100">
                    Cập nhật
                </button>
            </div>
        `;
        notification.className = 'fixed top-4 right-4 z-50 max-w-sm';
        
        document.body.appendChild(notification);
        
        // Auto hide after 10 seconds
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 10000);
    }

    updateApp() {
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.ready.then((registration) => {
                registration.update().then(() => {
                    window.location.reload();
                });
            });
        }
    }

    updateOnlineStatus(isOnline) {
        const statusIndicator = document.getElementById('online-status');
        if (statusIndicator) {
            statusIndicator.className = isOnline ? 
                'w-3 h-3 bg-green-500 rounded-full' : 
                'w-3 h-3 bg-red-500 rounded-full';
            statusIndicator.title = isOnline ? 'Trực tuyến' : 'Ngoại tuyến';
        }
    }

    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.innerHTML = `
            <div class="flex items-center space-x-3">
                <svg width="20" height="20" fill="currentColor" viewBox="0 0 20 20">
                    ${type === 'success' ? '<path d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"/>' :
                      type === 'warning' ? '<path d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"/>' :
                      '<path d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"/>'}
                </svg>
                <span>${message}</span>
            </div>
        `;
        
        const bgColor = type === 'success' ? 'bg-green-600' : 
                       type === 'warning' ? 'bg-yellow-600' : 'bg-blue-600';
        
        notification.className = `fixed top-4 right-4 ${bgColor} text-white p-4 rounded-lg shadow-lg z-50 max-w-sm`;
        
        document.body.appendChild(notification);
        
        // Auto hide after 5 seconds
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 5000);
    }

    // Request notification permission
    async requestNotificationPermission() {
        if ('Notification' in window) {
            const permission = await Notification.requestPermission();
            if (permission === 'granted') {
                console.log('PWA: Notification permission granted');
                return true;
            }
        }
        return false;
    }

    // Send notification
    sendNotification(title, options = {}) {
        if ('Notification' in window && Notification.permission === 'granted') {
            new Notification(title, {
                icon: '/static/images/icon-192x192.png',
                badge: '/static/images/icon-192x192.png',
                ...options
            });
        }
    }
}

// Initialize PWA Manager
let pwaManager;
document.addEventListener('DOMContentLoaded', () => {
    pwaManager = new PWAManager();
});

// Export for global access
window.pwaManager = pwaManager; 