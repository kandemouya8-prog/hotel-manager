// static/js/spa_service.js - VERSION CORRIGÉE
console.log('🔧 spa_service.js chargement démarré');

document.addEventListener('DOMContentLoaded', function() {
    console.log('✅ DOM complètement chargé');
    
    // Vérifier que Bootstrap est disponible
    if (typeof bootstrap === 'undefined') {
        console.error('❌ Bootstrap non trouvé');
        return;
    }
    console.log('✅ Bootstrap disponible');

    // Éléments du DOM
    const bookingModalElement = document.getElementById('spaBookingModal');
    const spaToastElement = document.getElementById('spaToast');
    
    if (!bookingModalElement) {
        console.error('❌ Modal non trouvé');
        return;
    }
    if (!spaToastElement) {
        console.error('❌ Toast non trouvé');
        return;
    }

    // Initialiser les composants Bootstrap
    const bookingModal = new bootstrap.Modal(bookingModalElement);
    const spaToast = new bootstrap.Toast(spaToastElement);
    
    console.log('✅ Composants Bootstrap initialisés');

    // Variables pour stocker les données du service
    let selectedService = null;

    // Gestion des boutons de réservation
    const bookButtons = document.querySelectorAll('.book-spa-btn');
    console.log(`✅ ${bookButtons.length} boutons de réservation trouvés`);

    bookButtons.forEach((button, index) => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            console.log(`🎯 Bouton ${index + 1} cliqué:`, this.dataset.serviceName);
            
            // Récupérer les données du service
            selectedService = {
                id: this.dataset.serviceId,
                name: this.dataset.serviceName,
                price: this.dataset.servicePrice,
                duration: this.dataset.serviceDuration,
                description: this.closest('.service-card').querySelector('.card-text').textContent
            };
            
            console.log('📦 Données du service:', selectedService);
            
            // Remplir le modal
            fillBookingModal(selectedService);
            
            // Afficher le modal
            console.log('🔄 Ouverture du modal...');
            bookingModal.show();
            
            // Forcer le recalcul du style après l'ouverture
            setTimeout(() => {
                bookingModalElement.style.display = 'block';
                bookingModalElement.classList.add('show');
                document.body.classList.add('modal-open');
                console.log('🎉 Modal devrait être visible maintenant');
            }, 50);
        });
    });

    // Remplir le modal avec les données du service
    function fillBookingModal(service) {
        console.log('📝 Remplissage du modal avec:', service.name);
        
        document.getElementById('spaServiceId').value = service.id;
        document.getElementById('spaServiceName').textContent = service.name;
        document.getElementById('spaServicePrice').textContent = formatPrice(service.price) + ' XOF';
        document.getElementById('spaServiceDuration').textContent = service.duration + ' minutes';
        document.getElementById('spaServiceDescription').textContent = service.description;
        
        // Générer les créneaux horaires
        generateTimeSlots(parseInt(service.duration));
        
        // Réinitialiser et configurer la date
        const dateInput = document.getElementById('spaBookingDate');
        dateInput.value = '';
        dateInput.min = new Date().toISOString().split('T')[0];
        
        console.log('✅ Modal rempli avec succès');
    }

    // Formater le prix avec espaces
    function formatPrice(price) {
        return parseInt(price).toString().replace(/\B(?=(\d{3})+(?!\d))/g, " ");
    }

    // Générer les créneaux horaires
    function generateTimeSlots(serviceDuration) {
        console.log('⏰ Génération des créneaux pour durée:', serviceDuration);
        
        const timeSelect = document.getElementById('spaBookingTime');
        timeSelect.innerHTML = '<option value="">Choisir une heure</option>';
        
        const startHour = 9;
        const endHour = 20;
        const slotDuration = 30;
        let slotCount = 0;
        
        for (let hour = startHour; hour < endHour; hour++) {
            for (let minute = 0; minute < 60; minute += slotDuration) {
                // Calculer l'heure de fin
                const endMinute = minute + serviceDuration;
                const endHourCalculated = hour + Math.floor(endMinute / 60);
                const finalMinute = endMinute % 60;
                
                // Vérifier si le créneau est dans les horaires d'ouverture
                if (endHourCalculated < endHour || (endHourCalculated === endHour && finalMinute === 0)) {
                    const timeString = `${hour.toString().padStart(2, '0')}:${minute.toString().padStart(2, '0')}`;
                    const option = document.createElement('option');
                    option.value = timeString;
                    option.textContent = timeString;
                    timeSelect.appendChild(option);
                    slotCount++;
                }
            }
        }
        
        console.log(`✅ ${slotCount} créneaux générés`);
    }

    // Confirmation de réservation
    document.getElementById('confirmSpaBooking').addEventListener('click', function() {
        console.log('📨 Confirmation de réservation cliquée');
        const formData = new FormData(document.getElementById('spaBookingForm'));
        
        // Validation
        if (!validateBookingForm(formData)) {
            return;
        }
        
        // Soumettre la réservation
        submitSpaBooking(formData);
    });

    // Validation du formulaire
    function validateBookingForm(formData) {
        const bookingDate = formData.get('booking_date');
        const bookingTime = formData.get('booking_time');
        
        console.log('📋 Validation du formulaire:', { bookingDate, bookingTime });
        
        if (!bookingDate || !bookingTime) {
            showToast('Veuillez sélectionner une date et une heure', 'error');
            return false;
        }
        
        return true;
    }

    // Soumission de la réservation
    function submitSpaBooking(formData) {
        console.log('🚀 Soumission de la réservation');
        
        const submitButton = document.getElementById('confirmSpaBooking');
        const originalText = submitButton.innerHTML;
        
        // Afficher le loading
        submitButton.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Réservation...';
        submitButton.disabled = true;
        
        // Simulation d'appel API
        setTimeout(() => {
            console.log('✅ Réservation simulée réussie');
            showToast('Réservation confirmée avec succès !', 'success');
            bookingModal.hide();
            
            // Réinitialiser le bouton
            submitButton.innerHTML = originalText;
            submitButton.disabled = false;
            
        }, 1500);
    }

    // Afficher les notifications
    function showToast(message, type = 'success') {
        console.log('💬 Toast:', message, type);
        
        const toast = document.getElementById('spaToast');
        const toastMessage = document.getElementById('spaToastMessage');
        
        // Changer la couleur
        toast.className = 'toast align-items-center text-white border-0';
        if (type === 'error') {
            toast.classList.add('bg-danger');
        } else if (type === 'warning') {
            toast.classList.add('bg-warning');
        } else {
            toast.classList.add('bg-success');
        }
        
        toastMessage.textContent = message;
        spaToast.show();
    }

    // Mettre à jour les créneaux quand la date change
    document.getElementById('spaBookingDate').addEventListener('change', function() {
        console.log('📅 Date changée:', this.value);
        if (selectedService) {
            generateTimeSlots(parseInt(selectedService.duration));
        }
    });

    // Écouter les événements du modal pour le débogage
    bookingModalElement.addEventListener('show.bs.modal', function() {
        console.log('🎪 Événement show.bs.modal déclenché');
    });
    
    bookingModalElement.addEventListener('shown.bs.modal', function() {
        console.log('👁️ Événement shown.bs.modal déclenché - Modal visible');
    });

    console.log('🎉 Configuration JavaScript terminée');
});

// Fonction globale pour tester depuis la console
window.debugSpaModal = function() {
    console.log('🔍 Debug manuel du modal Spa');
    const modal = document.getElementById('spaBookingModal');
    if (modal) {
        console.log('Modal trouvé:', modal);
        console.log('Classes:', modal.className);
        console.log('Style display:', modal.style.display);
    } else {
        console.error('Modal non trouvé');
    }
};