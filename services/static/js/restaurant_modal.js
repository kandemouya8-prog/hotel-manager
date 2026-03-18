// static/js/restaurant_modal.js
console.log('🎯 Restaurant Modal JS loaded');

class RestaurantModal {
    constructor() {
        this.modalElement = document.getElementById('restaurantModal');
        this.currentItem = null;
        
        if (!this.modalElement) {
            console.error('❌ Modal element not found');
            return;
        }
        
        this.modal = new bootstrap.Modal(this.modalElement);
        this.init();
    }

    init() {
        console.log('🔧 Initializing restaurant modal');
        this.bindEvents();
    }

    bindEvents() {
        // Boutons Commander - délégation d'événements
        document.addEventListener('click', (e) => {
            const commandBtn = e.target.closest('.command-btn');
            if (commandBtn) {
                this.handleCommandClick(commandBtn);
            }
        });

        // Boutons du modal
        this.bindModalEvents();
    }

    bindModalEvents() {
        // Bouton +
        const plusBtn = document.getElementById('modalPlus');
        if (plusBtn) {
            plusBtn.addEventListener('click', () => this.increaseQuantity());
            console.log('✅ Plus button bound');
        }

        // Bouton -
        const minusBtn = document.getElementById('modalMinus');
        if (minusBtn) {
            minusBtn.addEventListener('click', () => this.decreaseQuantity());
            console.log('✅ Minus button bound');
        }

        // Bouton Confirmer
        const confirmBtn = document.getElementById('modalConfirm');
        if (confirmBtn) {
            confirmBtn.addEventListener('click', () => this.confirmOrder());
            console.log('✅ Confirm button bound');
        }

        // Input quantité
        const quantityInput = document.getElementById('modalQuantity');
        if (quantityInput) {
            quantityInput.addEventListener('change', () => this.updateTotal());
            console.log('✅ Quantity input bound');
        }
    }

    handleCommandClick(button) {
        console.log('🛒 Command button clicked');
        
        const itemData = {
            id: button.getAttribute('data-item-id'),
            name: button.getAttribute('data-item-name'),
            price: parseFloat(button.getAttribute('data-item-price')),
            description: button.getAttribute('data-item-description') || 'Description non disponible'
        };

        this.openModal(itemData);
    }

    openModal(itemData) {
        console.log('📦 Opening modal with:', itemData);
        this.currentItem = itemData;

        // Remplir les informations du modal
        this.updateModalContent(itemData);
        
        // Ouvrir le modal
        this.modal.show();
    }

    updateModalContent(itemData) {
        // Nom et prix
        const nameElement = document.getElementById('modalItemName');
        const priceElement = document.getElementById('modalItemPrice');
        
        if (nameElement) nameElement.textContent = itemData.name;
        if (priceElement) priceElement.textContent = itemData.price.toLocaleString('fr-FR') + ' XOF';

        // Réinitialiser la quantité
        const quantityInput = document.getElementById('modalQuantity');
        if (quantityInput) quantityInput.value = 1;

        // Mettre à jour le total
        this.updateTotal();
    }

    increaseQuantity() {
        console.log('➕ Increasing quantity');
        const input = document.getElementById('modalQuantity');
        if (!input) return;

        let quantity = parseInt(input.value) || 1;
        if (quantity < 10) {
            input.value = quantity + 1;
            this.updateTotal();
        }
    }

    decreaseQuantity() {
        console.log('➖ Decreasing quantity');
        const input = document.getElementById('modalQuantity');
        if (!input) return;

        let quantity = parseInt(input.value) || 1;
        if (quantity > 1) {
            input.value = quantity - 1;
            this.updateTotal();
        }
    }

    updateTotal() {
        if (!this.currentItem) return;

        const quantityInput = document.getElementById('modalQuantity');
        const totalElement = document.getElementById('modalTotal');
        
        if (!quantityInput || !totalElement) return;

        const quantity = parseInt(quantityInput.value) || 1;
        const total = this.currentItem.price * quantity;

        totalElement.textContent = total.toLocaleString('fr-FR') + ' XOF';
        
        console.log(`💰 Total updated: ${quantity} x ${this.currentItem.price} = ${total}`);
    }

    confirmOrder() {
        console.log('✅ Confirming order');
        
        if (!this.currentItem) {
            alert('Aucun article sélectionné');
            return;
        }

        const quantityInput = document.getElementById('modalQuantity');
        const quantity = quantityInput ? parseInt(quantityInput.value) : 1;

        console.log(`🛒 Adding to cart: ${this.currentItem.name} x ${quantity}`);

        // Simulation d'ajout au panier
        this.simulateAddToCart(quantity);
    }

    simulateAddToCart(quantity) {
        // Afficher l'indicateur de chargement
        const confirmBtn = document.getElementById('modalConfirm');
        if (confirmBtn) {
            const originalText = confirmBtn.innerHTML;
            confirmBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Ajout...';
            confirmBtn.disabled = true;

            // Simulation d'AJAX
            setTimeout(() => {
                // Fermer le modal
                this.modal.hide();

                // Afficher notification
                this.showSuccessMessage(`${this.currentItem.name} ajouté au panier!`);

                // Mettre à jour le badge du panier
                this.updateCartBadge();

                // Restaurer le bouton
                confirmBtn.innerHTML = originalText;
                confirmBtn.disabled = false;

                console.log('🎉 Item successfully added to cart');
            }, 1000);
        }
    }

    showSuccessMessage(message) {
        // Créer un toast temporaire
        const toastContainer = document.createElement('div');
        toastContainer.className = 'toast-container position-fixed top-0 end-0 p-3';
        toastContainer.innerHTML = `
            <div class="toast show align-items-center text-white bg-success border-0" role="alert">
                <div class="d-flex">
                    <div class="toast-body">
                        <i class="fas fa-check-circle me-2"></i>${message}
                    </div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
                </div>
            </div>
        `;
        
        document.body.appendChild(toastContainer);

        // Supprimer après 3 secondes
        setTimeout(() => {
            if (toastContainer.parentNode) {
                toastContainer.parentNode.removeChild(toastContainer);
            }
        }, 3000);
    }

    updateCartBadge() {
        const cartBadge = document.getElementById('cartBadge');
        if (cartBadge) {
            let current = parseInt(cartBadge.textContent) || 0;
            cartBadge.textContent = current + 1;
            console.log('🔄 Cart badge updated:', cartBadge.textContent);
        }
    }
}

// Initialisation
function initRestaurantModal() {
    console.log('🚀 Initializing restaurant modal system');
    
    // Vérifier que Bootstrap est disponible
    if (typeof bootstrap === 'undefined') {
        console.error('❌ Bootstrap not loaded');
        return null;
    }

    // Vérifier que le modal existe
    if (!document.getElementById('restaurantModal')) {
        console.error('❌ Restaurant modal element not found');
        return null;
    }

    try {
        const restaurantModal = new RestaurantModal();
        console.log('✅ Restaurant modal initialized successfully');
        return restaurantModal;
    } catch (error) {
        console.error('❌ Error initializing restaurant modal:', error);
        return null;
    }
}

// Exporter pour utilisation globale
window.RestaurantModal = RestaurantModal;
window.initRestaurantModal = initRestaurantModal;

// Auto-initialisation quand le DOM est prêt
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function() {
        console.log('📄 DOM loaded - auto-initializing restaurant modal');
        window.restaurantModalInstance = initRestaurantModal();
    });
} else {
    console.log('📄 DOM already loaded - initializing restaurant modal');
    window.restaurantModalInstance = initRestaurantModal();
}